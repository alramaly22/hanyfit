"""The owner types an EGP price AND a SAR price; Saudi shoppers get the SAR one."""
from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Product
from .test_helpers import FawaterkCheckoutMixin
from .tests import TEST_SETTINGS, make_product


@override_settings(**TEST_SETTINGS)
class DualPriceTests(FawaterkCheckoutMixin, TestCase):
    def setUp(self):
        self.product = make_product(price="1000.00")

    def _set_country(self, code):
        self.client.post(reverse("set_country"), {"country": code, "next": "/"})

    def test_saudi_visitor_pays_the_typed_sar_price_not_a_conversion(self):
        self.product.price_sar = Decimal("123.00")
        self.product.save()
        self._set_country("SA")
        self.client.post(reverse("cart_add"), {"slug": self.product.slug, "size": "M", "quantity": 2})
        cart = self.client.get(reverse("cart")).context
        self.assertEqual(cart["subtotal"], Decimal("246.00"))   # 2 x 123, not 2 x 1000 x 0.078

    def test_egypt_visitor_still_pays_egp(self):
        self.product.price_sar = Decimal("123.00")
        self.product.save()
        self.client.post(reverse("cart_add"), {"slug": self.product.slug, "size": "M", "quantity": 1})
        self.assertEqual(self.client.get(reverse("cart")).context["subtotal"], Decimal("1000.00"))

    def test_missing_sar_price_falls_back_to_conversion(self):
        self._set_country("SA")
        self.assertEqual(self.product.price_for("SA"), (Decimal("1000.00") * Decimal("0.078")).quantize(Decimal("0.01")))

    def test_sale_price_pair_follows_the_country(self):
        self.product.compare_at_price = Decimal("1200.00")
        self.product.price_sar = Decimal("100.00")
        self.product.compare_at_price_sar = Decimal("150.00")
        self.product.save()
        self.assertEqual(self.product.compare_price_for("SA"), Decimal("150.00"))
        self.assertEqual(self.product.compare_price_for("EG"), Decimal("1200.00"))

    def test_shop_page_shows_the_sar_price_to_saudi_visitors(self):
        self.product.price_sar = Decimal("123.00")
        self.product.save()
        self._set_country("SA")
        html = self.client.get(reverse("store")).content.decode()
        self.assertIn("123 SAR", html)
