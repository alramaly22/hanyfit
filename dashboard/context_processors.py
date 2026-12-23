"""Navigation data for the dashboard shell.

Runs for every template render, so it returns immediately for any page that is
not part of the dashboard: public visitors never pay for these queries.
"""

from django.urls import reverse

from .registry import GROUPS, resources_in
from .access import allowed_sections
from .stock import stock_alert_counts


def _allowed_urls(can):
    urls = {"/", reverse("store"), reverse("supplements:home")}
    for section, name in (("overview", "dashboard_overview"), ("orders", "dashboard_orders"), ("stock", "dash_stock"),
                          ("meals", "dashboard_subscriptions"), ("media", "dash_media")):
        if can(section):
            urls.add(reverse(name))
    return urls


def nav(request):
    if not request.path.startswith("/dashboard/") or not request.user.is_authenticated:
        return {}

    from store.models import Order

    allowed = allowed_sections(request.user)
    can = (lambda s: True) if allowed is None else (lambda s: s in allowed)
    groups = []
    palette = [
        {"label": "Overview", "url": reverse("dashboard_overview"), "icon": "ri-dashboard-3-line", "group": "Go to"},
        {"label": "Orders", "url": reverse("dashboard_orders"), "icon": "ri-shopping-bag-3-line", "group": "Go to"},
        {"label": "Stock alerts", "url": reverse("dash_stock"), "icon": "ri-alarm-warning-line", "group": "Go to"},
        {"label": "Meal subscriptions", "url": reverse("dashboard_subscriptions"), "icon": "ri-repeat-line", "group": "Go to"},
        {"label": "Media library", "url": reverse("dash_media"), "icon": "ri-gallery-line", "group": "Go to"},
        {"label": "Open the website", "url": "/", "icon": "ri-external-link-line", "group": "Go to"},
        {"label": "Sportswear store", "url": reverse("store"), "icon": "ri-store-2-line", "group": "Go to"},
        {"label": "Supplements store", "url": reverse("supplements:home"), "icon": "ri-flask-line", "group": "Go to"},
    ]
    quick_new = []
    palette = [p for p in palette if p["group"] != "Go to" or p["url"] in _allowed_urls(can)]
    for key, label, icon in GROUPS:
        if not can(key):
            continue
        items = resources_in(key)
        groups.append({"key": key, "label": label, "icon": icon, "resources": items})
        for r in items:
            palette.append({"label": r.plural + " · " + label, "url": r.list_url(), "icon": r.icon, "group": "Manage"})
            if r.allow_create:
                palette.append({"label": f"New {r.singular}", "url": r.new_url(), "icon": "ri-add-circle-line", "group": "Create"})
                if r.key in ("products", "supplements", "categories", "coupons", "meals"):
                    quick_new.append({"label": f"New {r.singular}" + ("" if key == "meals" else f" ({label})"), "url": r.new_url(), "icon": r.icon})

    if request.user.is_superuser:
        palette.append({"label": "Team & access", "url": reverse("dash_team"), "icon": "ri-team-line", "group": "Go to"})
    return {
        "dash_can": {k: can(k) for k in ("overview", "orders", "stock", "apparel", "supplements", "meals", "media")},
        "dash_is_owner": request.user.is_superuser,
        "dash_groups": groups,
        "dash_palette": palette,
        "dash_quick_new": quick_new,
        "dash_stock_alerts": stock_alert_counts(),
        "dash_new_orders": Order.objects.filter(order_status=Order.OrderStatus.NEW).count(),
    }
