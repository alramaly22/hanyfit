"""Stock alerts for the dashboard.

A size (apparel) or flavour/size (supplements) raises an alert when it is live
and either sold out or at/below the "Alert at" level the owner typed in when
entering it. Nothing is stored: the list is computed from the current stock, so
it is always right the moment an order lowers a count or a delivery raises it.
"""

from django.db.models import F, Q
from django.urls import reverse

from store.models import ProductVariant
from supplements.models import SupplementVariant

OUT, LOW = "out", "low"


def _alert_filter():
    return Q(stock=0) | Q(low_stock_threshold__gt=0, stock__lte=F("low_stock_threshold"))


def _apparel():
    return ProductVariant.objects.select_related("product").filter(
        _alert_filter(), is_active=True, product__is_active=True
    )


def _supplements():
    return SupplementVariant.objects.select_related("product").filter(
        _alert_filter(), is_active=True, product__is_active=True
    )


def _row(shop, kind_key, variant, label):
    out = variant.stock == 0
    return {
        "shop": shop,
        "kind": OUT if out else LOW,
        "kind_key": kind_key,
        "pk": variant.pk,
        "product": variant.product.name,
        "label": label,
        "stock": variant.stock,
        "threshold": variant.low_stock_threshold,
        "edit_url": reverse("dash_edit", args=["products" if kind_key == "apparel" else "supplements", variant.product_id]),
    }


def stock_alerts(limit=None):
    """Alerts for both shops: sold out first, then lowest stock first."""
    rows = [_row("Sportswear", "apparel", v, v.get_size_display()) for v in _apparel()]
    rows += [_row("Supplements", "supp", v, v.label or "Standard") for v in _supplements()]
    rows.sort(key=lambda r: (r["kind"] != OUT, r["stock"], r["product"].lower()))
    return rows[:limit] if limit else rows


def stock_alert_counts():
    out = _apparel().filter(stock=0).count() + _supplements().filter(stock=0).count()
    total = _apparel().count() + _supplements().count()
    return {"out": out, "low": total - out, "total": total}
