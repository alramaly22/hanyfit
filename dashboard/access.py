"""Section-level access for dashboard users (the owner picks the sections)."""

from django.urls import reverse

from .registry import BY_KEY

# url name -> section (resource urls are resolved by the resource's group)
URL_SECTIONS = {
    "dashboard_overview": "overview",
    "dashboard_orders": "orders",
    "dashboard_order_detail": "orders",
    "dash_stock": "stock",
    "dash_restock": "stock",
    "dash_media": "media",
    "dashboard_meals_home": "meals",
    "dashboard_subscriptions": "meals",
    "dashboard_subscription_detail": "meals",
}
OWNER_ONLY_PREFIX = "dash_team"
SECTION_HOME = [
    ("overview", "dashboard_overview"),
    ("orders", "dashboard_orders"),
    ("stock", "dash_stock"),
    ("media", "dash_media"),
    ("meals", "dashboard_subscriptions"),
]


def allowed_sections(user):
    """None means unrestricted; otherwise a set of section keys."""
    if user.is_superuser:
        return None
    access = getattr(user, "dashboard_access", None)
    if access is None:
        return None
    return access.allowed()


def section_for_request(request):
    match = getattr(request, "resolver_match", None)
    if not match:
        return None
    name = match.url_name or ""
    if name.startswith(OWNER_ONLY_PREFIX):
        return "owner"
    if name in URL_SECTIONS:
        return URL_SECTIONS[name]
    key = match.kwargs.get("key")
    if key in BY_KEY:
        return BY_KEY[key].group  # apparel / supplements / meals
    if name == "dashboard_media_upload":
        return "upload"
    return None


def user_can(request):
    section = section_for_request(request)
    allowed = allowed_sections(request.user)
    if section == "owner":
        return request.user.is_superuser
    if allowed is None or section is None:
        return True
    if section == "upload":  # picture upload button inside any editor
        return bool(allowed & {"apparel", "supplements", "meals", "media"})
    return section in allowed


def first_allowed_url(user):
    allowed = allowed_sections(user)
    if allowed is None:
        return reverse("dashboard_overview")
    for section, url_name in SECTION_HOME:
        if section in allowed:
            return reverse(url_name)
    for group in ("apparel", "supplements"):
        if group in allowed:
            first = next((r for r in BY_KEY.values() if r.group == group), None)
            if first:
                return first.list_url()
    return None
