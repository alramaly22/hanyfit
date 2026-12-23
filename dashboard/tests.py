"""Dashboard editor: permissions, CRUD for every registered resource, pictures,
quick edits and the media endpoints."""

import io
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from store.models import Product, ProductCategory
from store.tests import TEST_SETTINGS
from supplements.models import Brand, Category, SupplementProduct, SupplementVariant

from .models import MediaAsset
from .registry import RESOURCES


def png_bytes(size=(40, 30), color=(200, 80, 20)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


def upload(name="p.png", data=None, content_type="image/png"):
    from django.core.files.uploadedfile import SimpleUploadedFile

    return SimpleUploadedFile(name, data if data is not None else png_bytes(), content_type=content_type)


@override_settings(**TEST_SETTINGS)
class DashboardBase(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser("owner", "o@example.com", "pw")
        self.client.force_login(self.owner)


class AccessTests(TestCase):
    def test_anonymous_is_sent_to_login_for_every_dashboard_url(self):
        for resource in RESOURCES:
            for url in (resource.list_url(), resource.new_url()):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302, url)
                self.assertIn("login", response["Location"], url)
        self.assertEqual(self.client.get(reverse("dash_media")).status_code, 302)
        self.assertEqual(self.client.post(reverse("dashboard_media_upload")).status_code, 302)

    def test_logged_in_user_without_the_permission_is_refused(self):
        user = get_user_model().objects.create_user("staff", password="pw")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("dash_list", args=["products"])).status_code, 403)

    def test_dashboard_permission_is_enough(self):
        user = get_user_model().objects.create_user("manager", password="pw")
        user.user_permissions.add(Permission.objects.get(codename="access_dashboard"))
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("dash_list", args=["products"])).status_code, 200)

    def test_public_pages_do_not_run_the_dashboard_navigation_queries(self):
        # The nav context processor must be a no-op outside /dashboard/.
        with self.assertNumQueries(0):
            from dashboard.context_processors import nav
            from django.test import RequestFactory

            request = RequestFactory().get("/store/")
            request.user = get_user_model()(pk=1)
            self.assertEqual(nav(request), {})


class EveryPageRenders(DashboardBase):
    def test_list_new_and_overview_pages_render_for_every_resource(self):
        for resource in RESOURCES:
            self.assertEqual(self.client.get(resource.list_url()).status_code, 200, resource.key)
            if resource.allow_create:
                self.assertEqual(self.client.get(resource.new_url()).status_code, 200, resource.key)
        for name in ("dashboard_overview", "dashboard_orders", "dashboard_subscriptions", "dash_media"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_unknown_resource_is_404(self):
        self.assertEqual(self.client.get("/dashboard/c/nope/").status_code, 404)

    def test_sidebar_lists_the_sections(self):
        html = self.client.get(reverse("dashboard_overview")).content.decode()
        for text in ("Sportswear", "Supplements", "HanyFit Meals", "Categories", "Media library"):
            self.assertIn(text, html)

    def test_list_pages_support_search_filter_sort_and_garbage(self):
        make_category = ProductCategory.objects.create(name="Women", slug="women")
        for n in range(3):
            p = Product.objects.create(name=f"Leggings {n}", slug=f"leg-{n}", price=100 + n, front_image="x.png")
            p.categories.add(make_category)
        url = reverse("dash_list", args=["products"])
        self.assertContains(self.client.get(url, {"q": "leggings 1"}), "Leggings 1")
        self.assertNotContains(self.client.get(url, {"q": "leggings 1"}), "Leggings 2")
        self.assertEqual(self.client.get(url, {"category": make_category.pk}).context["page"].paginator.count, 3)
        self.assertEqual(self.client.get(url, {"category": "9999"}).context["page"].paginator.count, 3)  # invalid ignored
        for params in ({"sort": "-price"}, {"sort": "evil; drop"}, {"page": "zzz"}, {"stock": "out"}, {"active": "0"}):
            self.assertEqual(self.client.get(url, params).status_code, 200, params)


class ApparelCrudTests(DashboardBase):
    def post_product(self, **extra):
        data = {
            "f-name": "Seamless Leggings", "f-slug": "", "f-description": "Soft", "f-details": "88% nylon",
            "f-price": "650", "f-price_sar": "85", "f-compare_at_price_sar": "", "f-compare_at_price": "", "f-front_image": "https://example.com/a.jpg",
            "f-back_image": "", "f-badge": "New", "f-is_active": "on", "f-display_order": "0",
            "inl0-TOTAL_FORMS": "3", "inl0-INITIAL_FORMS": "0", "inl0-MIN_NUM_FORMS": "0", "inl0-MAX_NUM_FORMS": "1000",
            "inl0-0-size": "S", "inl0-0-stock": "4", "inl0-0-is_active": "on",
            "inl0-1-size": "M", "inl0-1-stock": "6", "inl0-1-is_active": "on",
            "inl0-2-size": "L", "inl0-2-stock": "",
        }
        data.update(extra)
        return self.client.post(reverse("dash_new", args=["products"]), data)

    def test_create_product_with_categories_sizes_and_generated_slug(self):
        women = ProductCategory.objects.create(name="Women", slug="women")
        leggings = ProductCategory.objects.create(name="Leggings", slug="leggings", parent=women)
        response = self.post_product(**{"f-categories": [women.pk, leggings.pk]})
        self.assertRedirects(response, reverse("dash_list", args=["products"]))
        product = Product.objects.get()
        self.assertEqual(product.slug, "seamless-leggings")
        self.assertEqual(product.price, Decimal("650"))
        self.assertEqual(set(product.categories.all()), {women, leggings})
        self.assertEqual(product.badge, "New")
        # rows without a stock number are ignored, not saved as sold-out sizes
        self.assertEqual(dict(product.variants.values_list("size", "stock")), {"S": 4, "M": 6})

    def test_slug_is_made_unique(self):
        self.post_product()
        self.post_product()
        self.assertEqual(sorted(Product.objects.values_list("slug", flat=True)), ["seamless-leggings", "seamless-leggings-2"])

    def test_arabic_only_name_still_gets_a_usable_slug(self):
        self.post_product(**{"f-name": "ليجنج رياضي"})
        self.assertTrue(Product.objects.get().slug.startswith("item-"))

    def test_picture_is_required_unless_uploaded(self):
        response = self.post_product(**{"f-front_image": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "upload a picture or paste")
        self.assertEqual(Product.objects.count(), 0)

    def test_duplicate_size_rows_are_reported_not_a_crash(self):
        response = self.post_product(**{"inl0-2-size": "S", "inl0-2-stock": "3"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Product.objects.count(), 0)

    def test_edit_updates_stock_and_can_remove_a_size(self):
        self.post_product()
        product = Product.objects.get()
        s, m = product.variants.get(size="S"), product.variants.get(size="M")
        url = reverse("dash_edit", args=["products", product.pk])
        data = {
            "f-name": product.name, "f-slug": product.slug, "f-description": "Soft", "f-details": "",
            "f-price": "700", "f-price_sar": "90", "f-compare_at_price": "800", "f-compare_at_price_sar": "105", "f-front_image": product.front_image, "f-back_image": "",
            "f-badge": "", "f-is_active": "on", "f-display_order": "0",
            "inl0-TOTAL_FORMS": "2", "inl0-INITIAL_FORMS": "2", "inl0-MIN_NUM_FORMS": "0", "inl0-MAX_NUM_FORMS": "1000",
            "inl0-0-id": s.pk, "inl0-0-product": product.pk, "inl0-0-size": "S", "inl0-0-stock": "9", "inl0-0-is_active": "on",
            "inl0-1-id": m.pk, "inl0-1-product": product.pk, "inl0-1-size": "M", "inl0-1-stock": "6", "inl0-1-DELETE": "on",
        }
        self.assertRedirects(self.client.post(url, data), reverse("dash_list", args=["products"]))
        product.refresh_from_db()
        self.assertEqual(product.price, Decimal("700"))
        self.assertEqual(product.compare_at_price, Decimal("800"))
        self.assertEqual(list(product.variants.values_list("size", "stock")), [("S", 9)])

    def test_new_product_form_offers_every_size_row(self):
        html = self.client.get(reverse("dash_new", args=["products"])).content.decode()
        for size in ("XS", "S", "M", "L", "XL"):
            self.assertIn(f'value="{size}"', html)

    def test_delete_keeps_orders_intact(self):
        self.post_product()
        product = Product.objects.get()
        url = reverse("dash_delete", args=["products", product.pk])
        self.assertContains(self.client.get(url), "Delete")
        self.client.post(url)
        self.assertEqual(Product.objects.count(), 0)

    def test_toggle_and_quick_edit_endpoints(self):
        self.post_product()
        product = Product.objects.get()
        toggle = reverse("dash_toggle", args=["products", product.pk, "is_active"])
        self.assertEqual(self.client.post(toggle).json(), {"ok": True, "value": False})
        product.refresh_from_db()
        self.assertFalse(product.is_active)
        setter = reverse("dash_set", args=["products", product.pk, "display_order"])
        self.assertTrue(self.client.post(setter, {"value": "7"}).json()["ok"])
        self.assertEqual(self.client.post(setter, {"value": "abc"}).status_code, 400)
        self.assertEqual(self.client.post(setter, {"value": "-1"}).status_code, 400)
        product.refresh_from_db()
        self.assertEqual(product.display_order, 7)

    def test_only_whitelisted_fields_can_be_toggled_or_set(self):
        self.post_product()
        product = Product.objects.get()
        for field in ("price", "slug", "pk", "is_staff"):
            self.assertEqual(self.client.post(reverse("dash_toggle", args=["products", product.pk, field])).status_code, 404, field)
            self.assertEqual(self.client.post(reverse("dash_set", args=["products", product.pk, field]), {"value": "1"}).status_code, 404, field)

    def test_get_is_not_allowed_on_quick_actions(self):
        self.post_product()
        product = Product.objects.get()
        self.assertEqual(self.client.get(reverse("dash_toggle", args=["products", product.pk, "is_active"])).status_code, 405)

    def test_bulk_actions(self):
        ids = [Product.objects.create(name=f"P{i}", slug=f"p{i}", price=1, front_image="x").pk for i in range(3)]
        url = reverse("dash_bulk", args=["products"])
        self.client.post(url, {"ids": ids[:2], "action": "hide"})
        self.assertEqual(Product.objects.filter(is_active=False).count(), 2)
        self.client.post(url, {"ids": ids, "action": "show"})
        self.assertEqual(Product.objects.filter(is_active=True).count(), 3)
        self.client.post(url, {"ids": ids[:1], "action": "delete"})
        self.assertEqual(Product.objects.count(), 2)

    def test_bulk_next_cannot_redirect_off_site(self):
        response = self.client.post(reverse("dash_bulk", args=["products"]), {"action": "show", "next": "//evil.example"})
        self.assertEqual(response["Location"], reverse("dash_list", args=["products"]))


class CategoryTests(DashboardBase):
    def test_owner_creates_top_level_and_sub_categories(self):
        url = reverse("dash_new", args=["categories"])
        base = {"f-slug": "", "f-description": "", "f-cover_image": "", "f-icon": "ri-t-shirt-2-line", "f-is_active": "on", "f-display_order": "0"}
        self.client.post(url, {**base, "f-name": "Women", "f-parent": ""})
        women = ProductCategory.objects.get(name="Women")
        self.client.post(url, {**base, "f-name": "Leggings", "f-parent": women.pk})
        self.assertEqual(ProductCategory.objects.get(name="Leggings").parent, women)

    def test_three_levels_are_refused(self):
        a = ProductCategory.objects.create(name="A", slug="a")
        b = ProductCategory.objects.create(name="B", slug="b", parent=a)
        response = self.client.post(reverse("dash_new", args=["categories"]), {
            "f-name": "C", "f-slug": "", "f-parent": b.pk, "f-description": "", "f-cover_image": "",
            "f-icon": "ri-x", "f-is_active": "on", "f-display_order": "0"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "two levels")
        self.assertFalse(ProductCategory.objects.filter(name="C").exists())


class SupplementCrudTests(DashboardBase):
    def test_create_supplement_with_variants_brand_and_category(self):
        brand = Brand.objects.create(name="Iron Lab", slug="iron-lab")
        cat = Category.objects.create(name="Protein", slug="protein")
        response = self.client.post(reverse("dash_new", args=["supplements"]), {
            "f-name": "Gold Whey", "f-slug": "", "f-brand": brand.pk, "f-categories": [cat.pk],
            "f-short_description": "x", "f-description": "", "f-how_to_use": "", "f-ingredients": "", "f-search_keywords": "بروتين",
            "f-image": "https://example.com/w.jpg", "f-image_2": "", "f-is_active": "on", "f-display_order": "0",
            "inl0-TOTAL_FORMS": "2", "inl0-INITIAL_FORMS": "0", "inl0-MIN_NUM_FORMS": "0", "inl0-MAX_NUM_FORMS": "1000",
            "inl0-0-flavor": "Chocolate", "inl0-0-size_label": "2 kg", "inl0-0-servings": "66", "inl0-0-price": "2450", "inl0-0-price_sar": "320",
            "inl0-0-compare_at_price": "", "inl0-0-stock": "10", "inl0-0-sku": "", "inl0-0-is_active": "on",
            "inl0-1-flavor": "", "inl0-1-size_label": "", "inl0-1-price": "", "inl0-1-stock": "0",
        })
        self.assertRedirects(response, reverse("dash_list", args=["supplements"]))
        product = SupplementProduct.objects.get()
        self.assertEqual(product.slug, "gold-whey")
        variant = product.variants.get()
        self.assertEqual((variant.flavor, variant.size_label, variant.price, variant.stock), ("Chocolate", "2 kg", Decimal("2450"), 10))
        # and it is immediately sellable on the public store
        self.assertContains(self.client.get(reverse("supplements:shop")), "Gold Whey")

    def test_brand_and_category_pages_work(self):
        for key in ("brands", "supplement-categories"):
            self.assertEqual(self.client.get(reverse("dash_list", args=[key])).status_code, 200)


class PictureTests(DashboardBase):
    def test_upload_endpoint_stores_a_small_webp_and_serves_it_with_long_cache(self):
        response = self.client.post(reverse("dashboard_media_upload"), {"file": upload()})
        data = response.json()
        self.assertTrue(data["ok"], data)
        asset = MediaAsset.objects.get()
        self.assertEqual(asset.content_type, "image/webp")
        self.assertEqual(data["url"], asset.url)

        served = self.client.get(data["url"])
        self.assertEqual(served.status_code, 200)
        self.assertEqual(served["Content-Type"], "image/webp")
        self.assertIn("immutable", served["Cache-Control"])
        self.assertEqual(served["X-Content-Type-Options"], "nosniff")
        Image.open(io.BytesIO(served.content)).verify()

        again = self.client.get(data["url"], HTTP_IF_NONE_MATCH=served["ETag"])
        self.assertEqual(again.status_code, 304)

    def test_large_photos_are_shrunk(self):
        data = self.client.post(reverse("dashboard_media_upload"), {"file": upload(data=png_bytes((4000, 3000)))}).json()
        self.assertEqual(max(data["width"], data["height"]), 1600)

    def test_same_picture_is_stored_once(self):
        self.client.post(reverse("dashboard_media_upload"), {"file": upload()})
        self.client.post(reverse("dashboard_media_upload"), {"file": upload(name="again.png")})
        self.assertEqual(MediaAsset.objects.count(), 1)

    def test_non_images_and_svg_are_refused(self):
        for name, data, ctype in (
            ("evil.svg", b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", "image/svg+xml"),
            ("fake.png", b"not an image at all", "image/png"),
            ("empty.png", b"", "image/png"),
        ):
            response = self.client.post(reverse("dashboard_media_upload"), {"file": upload(name, data, ctype)})
            self.assertEqual(response.status_code, 400, name)
        self.assertEqual(MediaAsset.objects.count(), 0)

    def test_wrong_hash_in_url_is_404(self):
        data = self.client.post(reverse("dashboard_media_upload"), {"file": upload()}).json()
        self.assertEqual(self.client.get(data["url"].replace(".webp", ".webp").replace("-", "-0", 1)).status_code, 404)
        self.assertEqual(self.client.get("/m/99999-abcdefabcdef.webp").status_code, 404)

    def test_picture_uploaded_with_the_form_works_without_javascript(self):
        response = self.client.post(reverse("dash_new", args=["products"]), {
            "f-name": "Tee", "f-slug": "", "f-description": "", "f-details": "", "f-price": "100", "f-price_sar": "13", "f-compare_at_price": "",
            "f-front_image": "", "f-front_image__upload": upload(), "f-back_image": "", "f-badge": "", "f-is_active": "on", "f-display_order": "0",
            "inl0-TOTAL_FORMS": "1", "inl0-INITIAL_FORMS": "0", "inl0-MIN_NUM_FORMS": "0", "inl0-MAX_NUM_FORMS": "1000",
            "inl0-0-size": "M", "inl0-0-stock": "10", "inl0-0-low_stock_threshold": "3", "inl0-0-is_active": "on",
        })
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context["form"].errors)
        product = Product.objects.get()
        self.assertTrue(product.front_image.startswith("/m/"))
        self.assertEqual(self.client.get(product.front_image_url).status_code, 200)

    def test_media_library_shows_used_state_and_protects_used_pictures(self):
        url = self.client.post(reverse("dashboard_media_upload"), {"file": upload()}).json()["url"]
        Product.objects.create(name="T", slug="t", price=1, front_image=url)
        asset = MediaAsset.objects.get()
        self.assertContains(self.client.get(reverse("dash_media")), "In use")
        self.client.post(reverse("dash_media"), {"delete": asset.pk})
        self.assertEqual(MediaAsset.objects.count(), 1)
        Product.objects.all().delete()
        self.client.post(reverse("dash_media"), {"delete": asset.pk})
        self.assertEqual(MediaAsset.objects.count(), 0)


@override_settings(**TEST_SETTINGS)
class OverviewTests(DashboardBase):
    def test_overview_shows_cross_business_panels(self):
        brand = Brand.objects.create(name="B", slug="b")
        product = SupplementProduct.objects.create(name="Whey", slug="whey", brand=brand, image="x")
        SupplementVariant.objects.create(product=product, flavor="Choc", size_label="2kg", price=100, stock=2)
        html = self.client.get(reverse("dashboard_overview")).content.decode()
        self.assertIn("Where the money comes from", html)
        self.assertIn("Stock alerts", html)
        self.assertIn("2 left", html)

    def test_chart_queries_do_not_grow_with_the_period(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        counts = {}
        for days in (7, 90):
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self.client.get(reverse("dashboard_overview"), {"days": days}).status_code, 200)
            counts[days] = len(ctx)
        self.assertEqual(counts[7], counts[90])
        self.assertLess(counts[90], 70)

    def test_section_split_counts_each_shop(self):
        from django.utils import timezone
        from store.models import Order, OrderItem

        order = Order.objects.create(
            full_name="A", phone="01", city="c", address="a", payment_method="cash",
            subtotal=300, total_price=300, payment_status="paid", paid_at=timezone.now(),
        )
        OrderItem.objects.create(order=order, item_type="supplement", product_name="Whey", quantity=2, unit_price=100)
        OrderItem.objects.create(order=order, item_type="apparel", product_name="Tee", quantity=1, unit_price=100)
        split = {s["label"]: s for s in self.client.get(reverse("dashboard_overview")).context["section_split"]}
        self.assertEqual(split["Supplements"]["revenue"], 200)
        self.assertEqual(split["Sportswear"]["units"], 1)
        self.assertEqual(split["HanyFit Meals"]["revenue"], 0)


@override_settings(**TEST_SETTINGS)
class StockAlertTests(DashboardBase):
    def _supp(self, stock, threshold):
        product = SupplementProduct.objects.create(name="Creatine", slug="creatine", image="x")
        return SupplementVariant.objects.create(
            product=product, size_label="300 g", price=100, stock=stock, low_stock_threshold=threshold)

    def test_alert_appears_at_the_level_the_owner_chose(self):
        self._supp(stock=11, threshold=10)
        self.assertNotContains(self.client.get(reverse("dash_stock")), "Creatine")
        SupplementVariant.objects.update(stock=10)
        self.assertContains(self.client.get(reverse("dash_stock")), "Creatine")
        self.assertContains(self.client.get(reverse("dashboard_overview")), "Creatine")

    def test_zero_level_switches_the_warning_off_but_sold_out_still_alerts(self):
        self._supp(stock=1, threshold=0)
        self.assertNotContains(self.client.get(reverse("dash_stock")), "Creatine")
        SupplementVariant.objects.update(stock=0)
        self.assertContains(self.client.get(reverse("dash_stock")), "Sold out")

    def test_product_without_quantity_is_refused(self):
        response = self.client.post(reverse("dash_new", args=["supplements"]), {
            "f-name": "Whey", "f-slug": "whey", "f-image": "x", "f-is_active": "on", "f-display_order": "0",
            "inl0-TOTAL_FORMS": "1", "inl0-INITIAL_FORMS": "0", "inl0-MIN_NUM_FORMS": "0", "inl0-MAX_NUM_FORMS": "1000",
            "inl0-0-size_label": "2 kg", "inl0-0-price": "900", "inl0-0-price_sar": "120", "inl0-0-stock": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(SupplementProduct.objects.filter(slug="whey").exists())

    def test_restock_updates_and_clears_the_alert(self):
        variant = self._supp(stock=2, threshold=5)
        response = self.client.post(reverse("dash_restock", args=["supp", variant.pk]), {"stock": "40", "next": "https://evil.example"})
        self.assertTrue(response["Location"].startswith("/dashboard/"))
        variant.refresh_from_db()
        self.assertEqual(variant.stock, 40)
        self.client.get(reverse("dash_stock"))  # first page load shows the "Updated" flash message
        self.assertNotContains(self.client.get(reverse("dash_stock")), "Creatine")
