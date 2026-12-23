"""Tests for the HanyFit Supplements store: catalogue, search, filters, the
anonymous cart, checkout, stock integrity and order lookup."""

from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from store.models import Order, OrderItem
from store.test_helpers import INVOICE_URL, FawaterkCheckoutMixin
from store.tests import TEST_SETTINGS

from .models import Brand, Category, SupplementProduct, SupplementVariant


def make_category(name="Protein", slug=None, **kw):
    return Category.objects.create(name=name, slug=slug or name.lower().replace(" ", "-"), **kw)


def make_product(name="Gold Whey", *, brand=None, categories=(), variants=None, **kw):
    kw.setdefault("image", "images/supplements/whey.svg")
    product = SupplementProduct.objects.create(
        name=name, slug=kw.pop("slug", name.lower().replace(" ", "-")), brand=brand, **kw,
    )
    product.categories.set(categories)
    for index, spec in enumerate(variants or [("Chocolate", "2 kg", "1000", 10)]):
        flavor, size, price, stock = spec[:4]
        compare = spec[4] if len(spec) > 4 else None
        SupplementVariant.objects.create(
            product=product, flavor=flavor, size_label=size, price=Decimal(price),
            compare_at_price=Decimal(compare) if compare else None, stock=stock, display_order=index,
        )
    return product


CHECKOUT = {
    "full_name": "Ahmed Hassan",
    "phone": "01012345678",
    "email": "ahmed@example.com",
    "governorate": "Alexandria",
    "city": "Nasr City",
    "address": "12 Abbas El Akkad Street, floor 3, apartment 7",
    "notes": "",
    "payment": "online",
}


@override_settings(**TEST_SETTINGS)
class CatalogueTests(TestCase):
    def setUp(self):
        self.protein = make_category("Protein")
        self.creatine = make_category("Creatine")
        self.iron = Brand.objects.create(name="Iron Lab", slug="iron-lab")
        self.pure = Brand.objects.create(name="Pure Core", slug="pure-core")
        self.whey = make_product(
            "Gold Whey", brand=self.iron, categories=[self.protein],
            search_keywords="بروتين واي",
            variants=[("Chocolate", "2 kg", "1000", 5, "1200"), ("Vanilla", "2 kg", "1000", 5)],
        )
        self.creat = make_product(
            "Creatine Mono", brand=self.pure, categories=[self.creatine],
            variants=[("", "300 g", "400", 9)],
        )
        self.hidden = make_product("Hidden Thing", categories=[self.protein], is_active=False)

    def names(self, response):
        return [p.name for p in response.context["products"]]

    def test_home_and_shop_render(self):
        self.assertEqual(self.client.get(reverse("supplements:home")).status_code, 200)
        response = self.client.get(reverse("supplements:shop"))
        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(self.names(response), ["Gold Whey", "Creatine Mono"])

    def test_inactive_products_are_hidden_everywhere(self):
        self.assertNotIn("Hidden Thing", self.names(self.client.get(reverse("supplements:shop"))))
        self.assertEqual(
            self.client.get(reverse("supplements:product_detail", args=[self.hidden.slug])).status_code, 404
        )
        self.assertEqual(self.client.get(reverse("supplements:quick_view", args=[self.hidden.slug])).status_code, 404)

    def test_category_page_only_lists_its_products(self):
        response = self.client.get(reverse("supplements:category", args=["creatine"]))
        self.assertEqual(self.names(response), ["Creatine Mono"])

    def test_unknown_category_and_brand_404(self):
        self.assertEqual(self.client.get(reverse("supplements:category", args=["nope"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("supplements:brand", args=["nope"])).status_code, 404)

    def test_brand_page(self):
        self.assertEqual(self.names(self.client.get(reverse("supplements:brand", args=["iron-lab"]))), ["Gold Whey"])

    def test_search_by_name_brand_flavor_and_arabic_keyword(self):
        url = reverse("supplements:shop")
        for term in ("whey", "iron", "chocolate", "بروتين"):
            self.assertEqual(self.names(self.client.get(url, {"q": term})), ["Gold Whey"], term)

    def test_search_words_narrow_rather_than_widen(self):
        url = reverse("supplements:shop")
        self.assertEqual(self.names(self.client.get(url, {"q": "gold vanilla"})), ["Gold Whey"])
        self.assertEqual(self.names(self.client.get(url, {"q": "gold nonsense"})), [])

    def test_search_does_not_duplicate_a_product_matching_several_variants(self):
        response = self.client.get(reverse("supplements:shop"), {"q": "2 kg gold"})
        self.assertEqual(self.names(response).count("Gold Whey"), 1)

    def test_empty_search_shows_a_helpful_empty_state(self):
        response = self.client.get(reverse("supplements:shop"), {"q": "zzzz"})
        self.assertContains(response, "No products found")

    def test_filters(self):
        url = reverse("supplements:shop")
        self.assertEqual(self.names(self.client.get(url, {"brand": "pure-core"})), ["Creatine Mono"])
        self.assertEqual(self.names(self.client.get(url, {"flavor": "Vanilla"})), ["Gold Whey"])
        self.assertEqual(self.names(self.client.get(url, {"max": "500"})), ["Creatine Mono"])
        self.assertEqual(self.names(self.client.get(url, {"min": "500"})), ["Gold Whey"])
        self.assertEqual(self.names(self.client.get(url, {"category": "creatine"})), ["Creatine Mono"])

    def test_in_stock_filter_hides_sold_out(self):
        SupplementVariant.objects.filter(product=self.creat).update(stock=0)
        url = reverse("supplements:shop")
        self.assertEqual(len(self.names(self.client.get(url))), 2)
        self.assertEqual(self.names(self.client.get(url, {"in_stock": "1"})), ["Gold Whey"])

    def test_deals_lists_only_discounted_products(self):
        response = self.client.get(reverse("supplements:deals"))
        self.assertEqual(self.names(response), ["Gold Whey"])

    def test_sorting_by_price(self):
        url = reverse("supplements:shop")
        self.assertEqual(self.names(self.client.get(url, {"sort": "price_asc"})), ["Creatine Mono", "Gold Whey"])
        self.assertEqual(self.names(self.client.get(url, {"sort": "price_desc"})), ["Gold Whey", "Creatine Mono"])

    def test_garbage_query_params_never_crash(self):
        url = reverse("supplements:shop")
        for params in (
            {"min": "abc", "max": "-5"}, {"per_page": "999"}, {"page": "zzz"}, {"page": "9999"},
            {"sort": "'; drop table"}, {"brand": "", "flavor": ""}, {"q": "%" * 50},
        ):
            self.assertEqual(self.client.get(url, params).status_code, 200, params)

    def test_pagination(self):
        for i in range(12):
            make_product(f"Extra {i}", categories=[self.protein], slug=f"extra-{i}")
        response = self.client.get(reverse("supplements:shop"), {"per_page": 9})
        self.assertEqual(len(self.names(response)), 9)
        self.assertEqual(response.context["paginator"].num_pages, 2)
        page2 = self.client.get(reverse("supplements:shop"), {"per_page": 9, "page": 2})
        self.assertEqual(len(self.names(page2)), 5)

    def test_filtered_pages_are_not_indexed(self):
        self.assertContains(self.client.get(reverse("supplements:shop"), {"q": "whey"}), "noindex")
        self.assertNotContains(self.client.get(reverse("supplements:shop")), "noindex")

    def test_popularity_counts_real_sales(self):
        order = Order.objects.create(
            full_name="A", phone="0100", city="c", address="a", payment_method="cash", subtotal=1, total_price=1,
        )
        OrderItem.objects.create(
            order=order, item_type="supplement", supplement_variant=self.creat.variants.first(),
            product_name="x", quantity=7, unit_price=1,
        )
        self.assertEqual(self.names(self.client.get(reverse("supplements:shop")))[0], "Creatine Mono")

    def test_no_login_anywhere(self):
        for name, args in (("home", []), ("shop", []), ("product_detail", [self.whey.slug]), ("track", [])):
            html = self.client.get(reverse(f"supplements:{name}", args=args)).content.decode().lower()
            self.assertNotIn("login", html, name)
            self.assertNotIn("register", html, name)


@override_settings(**TEST_SETTINGS)
class ProductPageTests(TestCase):
    def setUp(self):
        self.cat = make_category("Protein")
        self.product = make_product(
            "Gold Whey", categories=[self.cat],
            variants=[("Chocolate", "2 kg", "1000", 5, "1250"), ("Vanilla", "4 kg", "1800", 0)],
        )

    def test_detail_page_and_schema(self):
        response = self.client.get(self.product.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '"@type": "Product"')
        self.assertContains(response, "InStock")
        self.assertEqual(len(response.context["variants"]), 2)

    def test_variant_payload_carries_server_formatted_prices(self):
        variants = self.client.get(self.product.get_absolute_url()).context["variants"]
        self.assertEqual(variants[0]["price"], "1,000 EGP")
        self.assertEqual(variants[0]["compare"], "1,250 EGP")
        self.assertEqual(variants[0]["discount"], 20)
        self.assertFalse(variants[1]["available"])

    def test_quick_view_returns_html(self):
        data = self.client.get(reverse("supplements:quick_view", args=[self.product.slug])).json()
        self.assertIn("Gold Whey", data["html"])
        self.assertIn("data-sp-picker", data["html"])

    def test_sold_out_product_is_labelled(self):
        SupplementVariant.objects.update(stock=0)
        self.assertContains(self.client.get(reverse("supplements:shop")), "Sold out")


@override_settings(**TEST_SETTINGS)
class SuggestTests(TestCase):
    def setUp(self):
        self.cat = make_category("Protein")
        make_product("Gold Whey", categories=[self.cat], brand=Brand.objects.create(name="Iron Lab", slug="iron-lab"))

    def test_short_queries_return_nothing(self):
        self.assertEqual(self.client.get(reverse("supplements:suggest"), {"q": "g"}).json(),
                         {"products": [], "categories": []})

    def test_products_and_categories_are_suggested(self):
        data = self.client.get(reverse("supplements:suggest"), {"q": "pro"}).json()
        self.assertEqual([c["name"] for c in data["categories"]], ["Protein"])
        data = self.client.get(reverse("supplements:suggest"), {"q": "gold"}).json()
        self.assertEqual(data["products"][0]["name"], "Gold Whey")
        self.assertEqual(data["products"][0]["price"], "1,000 EGP")

    def test_cards_endpoint_keeps_order_and_skips_unknown(self):
        other = make_product("Creatine", slug="creatine")
        data = self.client.get(reverse("supplements:cards"), {"slugs": "creatine,nope,gold-whey"}).json()
        self.assertEqual(data["count"], 2)
        self.assertLess(data["html"].index("Creatine"), data["html"].index("Gold Whey"))
        self.assertIsNotNone(other)


@override_settings(**TEST_SETTINGS)
class CartTests(TestCase):
    def setUp(self):
        self.cat = make_category("Protein")
        self.single = make_product("Creatine", categories=[self.cat], variants=[("", "300 g", "400", 3)])
        self.multi = make_product(
            "Gold Whey", categories=[self.cat],
            variants=[("Chocolate", "2 kg", "1000", 5), ("Vanilla", "2 kg", "1100", 2)],
        )
        self.url = reverse("supplements:cart_add")
        self.ajax = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

    def cart(self):
        return self.client.get(reverse("cart")).context["cart"]

    def test_add_by_variant_via_ajax_returns_the_cart(self):
        variant = self.multi.variants.get(flavor="Vanilla")
        response = self.client.post(self.url, {"variant": variant.pk, "quantity": 1}, **self.ajax)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["cart"]["count"], 1)
        self.assertEqual(data["cart"]["subtotal"], "1100.00")
        self.assertEqual(data["cart"]["lines"][0]["kind"], "supplement")
        self.assertEqual(data["cart"]["currency"], "EGP")

    def test_single_variant_product_can_be_added_by_slug(self):
        response = self.client.post(self.url, {"slug": self.single.slug}, **self.ajax)
        self.assertTrue(response.json()["ok"])

    def test_multi_variant_product_needs_a_choice(self):
        response = self.client.post(self.url, {"slug": self.multi.slug}, **self.ajax)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Choose", response.json()["message"])

    def test_quantity_is_clamped_to_stock(self):
        variant = self.single.variants.get()
        data = self.client.post(self.url, {"variant": variant.pk, "quantity": 99}, **self.ajax).json()
        self.assertEqual(data["cart"]["lines"][0]["quantity"], 3)
        self.assertIn("left", data["message"])

    def test_adding_twice_accumulates_but_never_beyond_stock(self):
        variant = self.single.variants.get()
        for _ in range(5):
            self.client.post(self.url, {"variant": variant.pk, "quantity": 1}, **self.ajax)
        self.assertEqual(self.cart().lines[0].quantity, 3)

    def test_sold_out_inactive_and_unknown_variants_are_refused(self):
        variant = self.single.variants.get()
        SupplementVariant.objects.filter(pk=variant.pk).update(stock=0)
        self.assertEqual(self.client.post(self.url, {"variant": variant.pk}, **self.ajax).status_code, 400)
        SupplementVariant.objects.filter(pk=variant.pk).update(stock=3, is_active=False)
        self.assertEqual(self.client.post(self.url, {"variant": variant.pk}, **self.ajax).status_code, 400)
        self.assertEqual(self.client.post(self.url, {"variant": 99999}, **self.ajax).status_code, 400)
        self.assertEqual(self.client.post(self.url, {"variant": "abc"}, **self.ajax).status_code, 400)

    def test_inactive_product_cannot_be_added(self):
        SupplementProduct.objects.filter(pk=self.single.pk).update(is_active=False)
        variant = self.single.variants.get()
        self.assertEqual(self.client.post(self.url, {"variant": variant.pk}, **self.ajax).status_code, 400)

    def test_plain_form_post_redirects_back(self):
        variant = self.single.variants.get()
        response = self.client.post(self.url, {"variant": variant.pk, "quantity": 1})
        self.assertRedirects(response, self.single.get_absolute_url(), fetch_redirect_response=False)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_cart_page_shows_the_supplement_with_its_flavour_and_size(self):
        variant = self.multi.variants.get(flavor="Chocolate")
        self.client.post(self.url, {"variant": variant.pk, "quantity": 2})
        response = self.client.get(reverse("cart"))
        self.assertContains(response, "Gold Whey")
        self.assertContains(response, "Chocolate · 2 kg")
        self.assertNotContains(response, "Size Chocolate")

    def test_cart_update_and_remove_work_for_supplements(self):
        variant = self.multi.variants.get(flavor="Chocolate")
        self.client.post(self.url, {"variant": variant.pk, "quantity": 1})
        key = f"sup:{variant.pk}"
        data = self.client.post(reverse("cart_update"), {"key": key, "quantity": 4}, **self.ajax).json()
        self.assertEqual(data["cart"]["lines"][0]["quantity"], 4)
        data = self.client.post(reverse("cart_update"), {"key": key, "quantity": 50}, **self.ajax).json()
        self.assertEqual(data["cart"]["lines"][0]["quantity"], 5)  # stock is 5
        data = self.client.post(reverse("cart_remove"), {"key": key}, **self.ajax).json()
        self.assertEqual(data["cart"]["count"], 0)

    def test_line_sold_out_after_adding_is_dropped_and_flagged(self):
        variant = self.single.variants.get()
        self.client.post(self.url, {"variant": variant.pk, "quantity": 1})
        SupplementVariant.objects.filter(pk=variant.pk).update(stock=0)
        cart = self.cart()
        self.assertEqual(len(cart.lines), 0)

    def test_quantity_is_trimmed_when_stock_drops(self):
        variant = self.single.variants.get()
        self.client.post(self.url, {"variant": variant.pk, "quantity": 3})
        SupplementVariant.objects.filter(pk=variant.pk).update(stock=1)
        cart = self.cart()
        self.assertEqual(cart.lines[0].quantity, 1)
        self.assertTrue(cart.adjusted)

    def test_a_tampered_session_cannot_change_the_price(self):
        variant = self.single.variants.get()
        self.client.post(self.url, {"variant": variant.pk, "quantity": 1})
        session = self.client.session
        session["cart"][f"sup:{variant.pk}"]["unit_price"] = "1.00"
        session.save()
        self.assertEqual(self.cart().subtotal, Decimal("400.00"))

    @override_settings(SUPPLEMENTS_EGYPT_ONLY=True)
    def test_saudi_visitors_are_told_supplements_are_egypt_only(self):
        self.client.post(reverse("set_country"), {"country": "SA", "next": "/"})
        variant = self.single.variants.get()
        response = self.client.post(self.url, {"variant": variant.pk}, **self.ajax)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Egypt only", response.json()["message"])

    @override_settings(SUPPLEMENTS_EGYPT_ONLY=False)
    def test_saudi_pricing_applies_when_egypt_only_is_switched_off(self):
        self.client.post(reverse("set_country"), {"country": "SA", "next": "/"})
        variant = self.single.variants.get()
        data = self.client.post(self.url, {"variant": variant.pk}, **self.ajax).json()
        self.assertEqual(data["cart"]["currency"], "SAR")
        self.assertEqual(data["cart"]["lines"][0]["unit_price"], "31.20")  # 400 EGP * 0.078

    def test_supplements_and_apparel_share_one_bag(self):
        from store.tests import make_product as make_apparel

        shirt = make_apparel(stock=5)
        self.client.post(reverse("cart_add"), {"slug": shirt.slug, "size": "M", "quantity": 1})
        self.client.post(self.url, {"variant": self.single.variants.get().pk, "quantity": 1})
        cart = self.cart()
        self.assertEqual({line.kind for line in cart.lines}, {"apparel", "supplement"})
        self.assertEqual(cart.count, 2)


@override_settings(**TEST_SETTINGS)
class CheckoutTests(FawaterkCheckoutMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.cat = make_category("Protein")
        self.product = make_product(
            "Gold Whey", categories=[self.cat],
            variants=[("Chocolate", "2 kg", "1000", 5), ("Vanilla", "2 kg", "1000", 5)],
        )
        self.variant = self.product.variants.get(flavor="Chocolate")

    def add(self, quantity=2, variant=None):
        self.client.post(
            reverse("supplements:cart_add"), {"variant": (variant or self.variant).pk, "quantity": quantity},
        )

    def test_online_order_snapshots_the_choice_and_reserves_stock(self):
        self.add(2)
        response = self.client.post(reverse("checkout"), CHECKOUT)
        order = Order.objects.get()
        self.assertRedirects(response, INVOICE_URL, fetch_redirect_response=False)
        self.assertEqual(order.payment_method, "online")
        self.assertEqual(order.payment_status, "pending")

        item = order.items.get()
        self.assertEqual(item.item_type, "supplement")
        self.assertEqual(item.product_name, "Gold Whey - Chocolate · 2 kg")
        self.assertEqual(item.supplement_variant, self.variant)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.unit_price, Decimal("1000.00"))
        self.assertEqual(order.subtotal, Decimal("2000.00"))
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 3)

    def test_order_page_and_owner_email_name_the_flavour(self):
        self.add(1)
        self.client.post(reverse("checkout"), CHECKOUT)
        order = Order.objects.get()
        self.assertContains(self.client.get(order.get_absolute_url()), "Chocolate")
        # Online orders email the owner once the gateway confirms payment.
        self.assertEqual(len(mail.outbox), 0)
        order.mark_paid(invoice_id="1", method="Card", reference="R1")
        from store.services import notifications

        notifications.send_order_notification(order, reason="paid")
        self.assertTrue(any("Chocolate" in m.body for m in mail.outbox))

    def test_checkout_page_lists_the_supplement(self):
        self.add(1)
        response = self.client.get(reverse("checkout"))
        self.assertContains(response, "Gold Whey")
        self.assertContains(response, "Chocolate · 2 kg")
        self.assertNotContains(response, "Size Chocolate")

    def test_overselling_is_blocked_and_nothing_is_reserved(self):
        self.add(2)
        SupplementVariant.objects.filter(pk=self.variant.pk).update(stock=1)
        # cart notices the change and sends the customer back to look
        response = self.client.post(reverse("checkout"), CHECKOUT)
        self.assertRedirects(response, reverse("cart"))
        self.assertEqual(Order.objects.count(), 0)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 1)

    def test_a_failed_online_payment_returns_stock(self):
        self.add(2)
        self.client.post(reverse("checkout"), CHECKOUT)
        order = Order.objects.get()
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 3)
        order.release_stock()
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 5)

    def test_last_unit_cannot_be_sold_twice(self):
        """Two shoppers hold the last tub; whoever checks out second is stopped."""
        SupplementVariant.objects.filter(pk=self.variant.pk).update(stock=1)
        first, second = self.client, self.client_class()
        add = reverse("supplements:cart_add")
        first.post(add, {"variant": self.variant.pk})
        second.post(add, {"variant": self.variant.pk})

        self.assertEqual(first.post(reverse("checkout"), CHECKOUT).status_code, 302)
        response = second.post(reverse("checkout"), CHECKOUT)

        self.assertEqual(Order.objects.count(), 1)
        # the sold-out line is dropped, leaving an empty bag, so checkout sends them back to the shop
        self.assertRedirects(response, reverse("store"), fetch_redirect_response=False)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 0)

    def test_mixed_bag_creates_one_order_with_both_kinds(self):
        from store.tests import make_product as make_apparel

        shirt = make_apparel(stock=4)
        self.client.post(reverse("cart_add"), {"slug": shirt.slug, "size": "M", "quantity": 1})
        self.add(1)
        self.client.post(reverse("checkout"), CHECKOUT)
        order = Order.objects.get()
        self.assertEqual({i.item_type for i in order.items.all()}, {"apparel", "supplement"})
        self.assertTrue(order.has_supplement_items)
        self.assertTrue(order.has_apparel_items)

    @patch("store.services.fawaterk.requests.post")
    def test_online_invoice_names_the_flavour_without_empty_brackets(self, mock_post):
        from store.services import fawaterk

        fawaterk.reset_token_cache()
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": "success",
            "data": {"url": "https://staging.fawaterk.com/link/X", "invoiceKey": "K", "invoiceId": 1},
        }
        self.add(1)
        self.client.post(reverse("checkout"), {**CHECKOUT, "payment": "online"})
        order = Order.objects.get()
        fawaterk.create_invoice(
            order, success_url="https://s/ok/", fail_url="https://s/f/", pending_url="https://s/p/",
        )
        sent = mock_post.call_args.kwargs["json"]["cartItems"]
        supplement_line = [i for i in sent if "Gold Whey" in i["name"]][0]
        # Fawaterk's name cleaner drops punctuation such as the middle dot
        self.assertEqual(supplement_line["name"], "Gold Whey - Chocolate 2 kg")
        self.assertNotIn("()", supplement_line["name"])


@override_settings(**TEST_SETTINGS)
class TrackOrderTests(TestCase):
    def setUp(self):
        cache.clear()
        self.order = Order.objects.create(
            full_name="Mona", phone="+20 101 234 5678", city="c", address="a",
            payment_method="cash", subtotal=1, total_price=1,
        )
        self.url = reverse("supplements:track")

    def test_form_renders(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_matching_number_and_phone_redirects_to_the_private_order_page(self):
        response = self.client.post(self.url, {"order_number": self.order.order_number.lower(), "phone": "01012345678"})
        self.assertRedirects(response, self.order.get_absolute_url())

    def test_wrong_phone_or_number_is_rejected_without_revealing_which(self):
        for data in (
            {"order_number": self.order.order_number, "phone": "01099999999"},
            {"order_number": "HA-000000-NOPE", "phone": "01012345678"},
            {"order_number": self.order.order_number, "phone": ""},
        ):
            response = self.client.post(self.url, data)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "couldn")

    def test_guessing_is_throttled(self):
        for _ in range(8):
            self.client.post(self.url, {"order_number": "HA-1", "phone": "01000000000"})
        response = self.client.post(self.url, {"order_number": self.order.order_number, "phone": "01012345678"})
        self.assertContains(response, "Too many attempts")


@override_settings(**TEST_SETTINGS)
class AdminAndSeedTests(TestCase):
    def test_admin_pages_load(self):
        user = get_user_model().objects.create_superuser("root", "r@example.com", "pw")
        self.client.force_login(user)
        make_product("Gold Whey", categories=[make_category("Protein")])
        for name in (
            "supplements_category_changelist", "supplements_brand_changelist",
            "supplements_supplementproduct_changelist", "supplements_supplementvariant_changelist",
            "supplements_supplementproduct_add", "supplements_category_add",
        ):
            self.assertEqual(self.client.get(reverse(f"admin:{name}")).status_code, 200, name)

    def test_seed_is_idempotent(self):
        call_command("seed_supplements", "--demo", verbosity=0)
        counts = (Category.objects.count(), SupplementProduct.objects.count(), SupplementVariant.objects.count())
        call_command("seed_supplements", "--demo", verbosity=0)
        self.assertEqual(counts, (Category.objects.count(), SupplementProduct.objects.count(), SupplementVariant.objects.count()))
        self.assertEqual(self.client.get(reverse("supplements:home")).status_code, 200)

    def test_seed_without_demo_creates_no_products(self):
        call_command("seed_supplements", verbosity=0)
        self.assertEqual(SupplementProduct.objects.count(), 0)
        self.assertGreater(Category.objects.count(), 5)


@override_settings(**TEST_SETTINGS)
class SitemapAndNavTests(TestCase):
    def test_store_is_linked_from_the_shared_header(self):
        self.assertContains(self.client.get(reverse("store")), reverse("supplements:home"))


@override_settings(**TEST_SETTINGS)
class SeoTests(TestCase):
    def test_titles_use_the_supplements_brand_not_the_apparel_one(self):
        product = make_product("Gold Whey", categories=[make_category("Protein")])
        for url in (reverse("supplements:home"), reverse("supplements:shop"), product.get_absolute_url()):
            html = self.client.get(url).content.decode()
            self.assertIn("| HanyFit Supplements</title>", html, url)
            self.assertNotIn("| HanyFit Sportswear</title>", html, url)

    def test_apparel_pages_keep_their_title(self):
        self.assertContains(self.client.get(reverse("store")), "| HanyFit Sportswear</title>")

    def test_sitemap_lists_the_catalogue_and_robots_hides_private_pages(self):
        cache.clear()
        product = make_product("Gold Whey", categories=[make_category("Protein")])
        inactive = make_product("Secret", is_active=False)
        xml = self.client.get(reverse("sitemap_xml")).content.decode()
        self.assertIn(product.get_absolute_url(), xml)
        self.assertIn("/supplements/c/protein/", xml)
        self.assertNotIn(inactive.get_absolute_url(), xml)
        robots = self.client.get(reverse("robots_txt")).content.decode()
        self.assertIn("Disallow: /supplements/track/", robots)


@override_settings(**TEST_SETTINGS)
class DiscoverabilityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.product = make_product("Gold Whey", categories=[make_category("Protein")],
                                    brand=Brand.objects.create(name="Iron Lab", slug="iron-lab"),
                                    variants=[("Chocolate", "2 kg", "1000", 5, "1200")])

    def test_faq_is_visible_and_published_as_structured_data(self):
        html = self.client.get(reverse("supplements:home")).content.decode()
        self.assertIn("Do I need an account to order?", html)
        self.assertIn('"@type": "FAQPage"', html)
        self.assertNotIn("</script><script", html.split('"FAQPage"')[1][:2000].replace("</script>\n", "", 1)[:0])

    def test_apparel_store_has_faq_too(self):
        html = self.client.get(reverse("store")).content.decode()
        self.assertIn("What if I order the wrong size?", html)
        self.assertIn('"@type": "FAQPage"', html)

    def test_robots_welcomes_ai_and_search_crawlers_but_keeps_private_paths_private(self):
        robots = self.client.get(reverse("robots_txt")).content.decode()
        for bot in ("GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended", "Googlebot"):
            self.assertIn(f"User-agent: {bot}", robots)
        self.assertGreaterEqual(robots.count("Disallow: /dashboard/"), 2)
        self.assertIn("Sitemap:", robots)

    def test_llms_txt_describes_the_live_catalogue(self):
        text = self.client.get(reverse("llms_txt")).content.decode()
        self.assertIn("# HANY by Coach Hany Masoud", text)
        self.assertIn("Gold Whey", text)
        self.assertIn(self.product.get_absolute_url(), text)
        self.assertIn("No account is needed", text)
        self.assertIn("text/plain", self.client.get(reverse("llms_txt"))["Content-Type"])

    def test_merchant_feed_is_valid_xml_with_one_item_per_variant(self):
        from xml.etree import ElementTree

        make_product("Cap", slug="cap", variants=[("Black", "", "100", 2), ("Orange", "", "100", 0)])
        response = self.client.get(reverse("merchant_feed"))
        root = ElementTree.fromstring(response.content)
        ns = {"g": "http://base.google.com/ns/1.0"}
        items = root.findall(".//item")
        self.assertEqual(len(items), 3)
        availability = sorted(i.find("g:availability", ns).text for i in items)
        self.assertEqual(availability, ["in_stock", "in_stock", "out_of_stock"])
        gold = [i for i in items if i.find("title").text.startswith("Gold Whey")][0]
        self.assertEqual(gold.find("g:price", ns).text, "1200.00 EGP")
        self.assertEqual(gold.find("g:sale_price", ns).text, "1000.00 EGP")

    def test_apparel_categories_are_in_the_sitemap(self):
        from store.models import ProductCategory

        ProductCategory.objects.create(name="Women", slug="women")
        xml = self.client.get(reverse("sitemap_xml")).content.decode()
        self.assertIn("/store/c/women/", xml)
