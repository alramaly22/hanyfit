"""Shared helpers for tests that POST to checkout.

Checkout is online-only: every successful POST creates an ONLINE order and
redirects to the Fawaterk invoice URL. These helpers configure the gateway
and mock the single outbound HTTP call so tests can exercise the real flow.
"""

import itertools
from unittest.mock import patch

from django.conf import settings
from django.test import override_settings

INVOICE_URL = "https://staging.fawaterk.com/link/TEST"

_invoice_ids = itertools.count(900001)


def _fake_post(*args, **kwargs):
    from unittest.mock import MagicMock

    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "status": "success",
        "data": {
            "url": INVOICE_URL,
            "invoiceKey": "K",
            "invoiceId": next(_invoice_ids),
        },
    }
    return response


class FawaterkCheckoutMixin:
    """Configure the gateway and mock invoice creation for checkout tests.

    Put it first in the bases: ``class X(FawaterkCheckoutMixin, TestCase)``.
    If the class defines its own setUp it must call ``super().setUp()``.
    """

    invoice_url = INVOICE_URL

    def setUp(self):
        super().setUp()
        # Keep a key the test class already configured (webhook tests sign
        # payloads with it); otherwise configure one.
        if not settings.FAWATERK_HASH_KEY:
            settings_override = override_settings(FAWATERK_HASH_KEY="test-key")
            settings_override.enable()
            self.addCleanup(settings_override.disable)
        patcher = patch(
            "store.services.fawaterk.requests.post", side_effect=_fake_post
        )
        self.fawaterk_post = patcher.start()
        self.addCleanup(patcher.stop)

    def assertRedirectsToInvoice(self, response):
        self.assertRedirects(
            response, INVOICE_URL, fetch_redirect_response=False
        )
