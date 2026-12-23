"""Views for the HanyFit Supplements store.

No view here needs (or offers) a login: browsing, searching, the cart and the
checkout are all anonymous, session-based. The cart, checkout, payment and
order pages are the shared ones in ``store`` -- this app only owns the
catalogue and the "add to bag" endpoint.
"""

import logging
import re
from decimal import Decimal, InvalidOperation

from django.core.cache import cache
from django.core.paginator import InvalidPage, Paginator
from django.db.models import Count, Exists, F, IntegerField, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from accounts.faq import SUPPLEMENTS_FAQ, faq_jsonld
from store import geo
from store.cart import get_cart
from store.models import Order, OrderItem
from store.pricing import (
    convert_to_country,
    currency_label_for,
    exchange_rate_for,
    free_shipping_threshold_for,
)
from store.services import tiktok
from store.templatetags.store_extras import money
from store.views import _json_or_redirect, _wants_json

from .models import (
    ZERO,
    Brand,
    Category,
    SupplementProduct,
    SupplementVariant,
    search_products,
)

logger = logging.getLogger(__name__)

PER_PAGE_CHOICES = (9, 12, 18, 24)
DEFAULT_PER_PAGE = 12

SORTS = {
    "popularity": "Sort by popularity",
    "newest": "Newest first",
    "price_asc": "Price: low to high",
    "price_desc": "Price: high to low",
    "name": "Name: A to Z",
}


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------

def _base_queryset():
    """Active products with everything a card needs, plus the numbers used for
    sorting. Both numbers are correlated subqueries, so they never multiply
    rows the way a join + aggregate would when other filters join variants."""
    cheapest = (
        SupplementVariant.objects.filter(product=OuterRef("pk"), is_active=True)
        .order_by("price")
        .values("price")[:1]
    )
    sold = (
        OrderItem.objects.filter(supplement_variant__product=OuterRef("pk"))
        .exclude(order__order_status=Order.OrderStatus.CANCELLED)
        .values("supplement_variant__product")
        .annotate(total=Sum("quantity"))
        .values("total")
    )
    return (
        SupplementProduct.objects.active()
        .with_related()
        .annotate(
            price_min=Subquery(cheapest),
            units_sold=Coalesce(Subquery(sold, output_field=IntegerField()), Value(0)),
        )
    )


def _decimal_or_none(raw):
    try:
        value = Decimal(str(raw).strip())
    except (InvalidOperation, ValueError, AttributeError):
        return None
    return value if value >= 0 else None


def _to_base_egp(display_amount, country):
    """Invert ``convert_to_country`` for a price typed in the visitor's currency."""
    rate = exchange_rate_for(country)
    if not rate:
        return display_amount
    return display_amount / rate


def _apply_filters(queryset, params, country):
    """Apply the sidebar/search filters from a ``QueryDict``."""
    text = (params.get("q") or "").strip()
    queryset = search_products(queryset, text)

    category_slug = (params.get("category") or "").strip()
    if category_slug:
        queryset = queryset.filter(categories__slug=category_slug, categories__is_active=True)

    brand_slugs = [b for b in params.getlist("brand") if b]
    if brand_slugs:
        queryset = queryset.filter(brand__slug__in=brand_slugs)

    flavors = [f for f in params.getlist("flavor") if f]
    if flavors:
        queryset = queryset.filter(variants__flavor__in=flavors, variants__is_active=True)

    low = _decimal_or_none(params.get("min"))
    high = _decimal_or_none(params.get("max"))
    if low is not None:
        queryset = queryset.filter(price_min__gte=_to_base_egp(low, country))
    if high is not None:
        queryset = queryset.filter(price_min__lte=_to_base_egp(high, country))

    if params.get("in_stock"):
        queryset = queryset.filter(variants__is_active=True, variants__stock__gt=0)

    if params.get("deals"):
        on_sale = SupplementVariant.objects.filter(
            product=OuterRef("pk"), is_active=True, compare_at_price__gt=F("price"),
        )
        queryset = queryset.filter(Exists(on_sale))

    return queryset.distinct()


def _apply_sort(queryset, sort):
    if sort == "newest":
        return queryset.order_by("-created_at", "pk")
    if sort == "price_asc":
        return queryset.order_by(F("price_min").asc(nulls_last=True), "pk")
    if sort == "price_desc":
        return queryset.order_by(F("price_min").desc(nulls_last=True), "pk")
    if sort == "name":
        return queryset.order_by("name", "pk")
    # popularity (default): staff-flagged best sellers first, then real sales,
    # then the owner's manual ordering.
    return queryset.order_by("-is_best_seller", "-units_sold", "display_order", "pk")


def _int_choice(raw, allowed, default):
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return value if value in allowed else default


def _querystring_without(request, *drop):
    """The current query string minus some keys (used by the pagination links)."""
    params = request.GET.copy()
    for key in drop:
        params.pop(key, None)
    return params.urlencode()


def _store_nav():
    """Active categories for the side rail / mega menu, with product counts."""
    return list(
        Category.objects.filter(is_active=True)
        .annotate(
            product_count=Count(
                "products", filter=Q(products__is_active=True), distinct=True,
            )
        )
        .order_by("display_order", "name")
    )


def _facets(scope_qs):
    """Brands / flavours / price bounds available inside ``scope_qs``."""
    product_ids = scope_qs.values("pk")
    brands = list(
        Brand.objects.filter(is_active=True, products__in=product_ids)
        .annotate(n=Count("products", distinct=True))
        .order_by("name")
    )
    flavors = list(
        SupplementVariant.objects.filter(
            product__in=product_ids, is_active=True,
        )
        .exclude(flavor="")
        .values_list("flavor", flat=True)
        .distinct()
        .order_by("flavor")
    )
    prices = list(
        SupplementVariant.objects.filter(product__in=product_ids, is_active=True)
        .values_list("price", flat=True)
    )
    return brands, flavors, (min(prices) if prices else ZERO), (max(prices) if prices else ZERO)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def _listing(request, *, category=None, brand=None, deals=False, title="", crumbs=None):
    country = geo.get_country(request)
    params = request.GET.copy()
    if category is not None:
        params["category"] = category.slug
    if deals:
        params["deals"] = "1"

    scope = _base_queryset()
    if brand is not None:
        scope = scope.filter(brand=brand)
    if category is not None:
        scope = scope.filter(categories__slug=category.slug).distinct()

    queryset = scope
    if brand is not None:
        params.setlist("brand", [brand.slug])
    # Category/brand are already applied to ``scope``; strip them so the
    # generic filter does not apply them twice.
    filter_params = params.copy()
    if category is not None:
        filter_params.pop("category", None)
    products_qs = _apply_filters(queryset, filter_params, country)

    sort = params.get("sort") if params.get("sort") in SORTS else "popularity"
    products_qs = _apply_sort(products_qs, sort)

    per_page = _int_choice(params.get("per_page"), PER_PAGE_CHOICES, DEFAULT_PER_PAGE)
    paginator = Paginator(products_qs, per_page)
    try:
        page = paginator.page(params.get("page") or 1)
    except (InvalidPage, ValueError):
        page = paginator.page(1)

    brands, flavors, low, high = _facets(scope)
    text = (params.get("q") or "").strip()

    return render(
        request,
        "supplements/catalogue.html",
        {
            "products": page.object_list,
            "page": page,
            "paginator": paginator,
            "total_results": paginator.count,
            "title": title or ("Search results" if text else "All supplements"),
            "active_category": category,
            "active_brand": brand,
            "is_deals": deals,
            "q": text,
            "sort": sort,
            "sorts": SORTS.items(),
            "per_page": per_page,
            "per_page_choices": PER_PAGE_CHOICES,
            "filter_brands": brands,
            "filter_flavors": flavors,
            "selected_brands": params.getlist("brand"),
            "selected_flavors": params.getlist("flavor"),
            "in_stock_only": bool(params.get("in_stock")),
            "min_price": _decimal_or_none(params.get("min")),
            "max_price": _decimal_or_none(params.get("max")),
            "price_floor": convert_to_country(low, country),
            "price_ceiling": convert_to_country(high, country),
            "keep_qs": _querystring_without(request, "page"),
            "crumbs": crumbs or [],
            "nav_categories": _store_nav(),
            "page_title": title or "Supplements",
        },
    )


@require_GET
def catalogue(request):
    return _listing(request, crumbs=[("Shop", "")])


@require_GET
def deals(request):
    return _listing(request, deals=True, title="Deals", crumbs=[("Deals", "")])


@require_GET
def category(request, slug):
    cat = get_object_or_404(Category, slug=slug, is_active=True)
    return _listing(request, category=cat, title=cat.name, crumbs=[(cat.name, "")])


@require_GET
def brand(request, slug):
    brand_obj = get_object_or_404(Brand, slug=slug, is_active=True)
    return _listing(request, brand=brand_obj, title=brand_obj.name, crumbs=[(brand_obj.name, "")])


@require_GET
def brand_list(request):
    brands = (
        Brand.objects.filter(is_active=True)
        .annotate(n=Count("products", filter=Q(products__is_active=True), distinct=True))
        .filter(n__gt=0)
        .order_by("name")
    )
    return render(
        request,
        "supplements/brands.html",
        {"brands": brands, "nav_categories": _store_nav(), "page_title": "Brands"},
    )


@require_GET
def home(request):
    base = _base_queryset()
    best = list(_apply_sort(base.filter(is_best_seller=True), "popularity")[:8])
    if len(best) < 4:
        best = list(_apply_sort(base, "popularity")[:8])
    newest = list(_apply_sort(base, "newest")[:8])
    featured = list(base.filter(is_featured=True).order_by("display_order")[:8])

    country = geo.get_country(request)
    return render(
        request,
        "supplements/home.html",
        {
            "best_sellers": best,
            "new_arrivals": newest,
            "featured": featured,
            "nav_categories": _store_nav(),
            "home_brands": list(
                Brand.objects.filter(is_active=True, products__is_active=True).distinct()[:12]
            ),
            "free_shipping_threshold": free_shipping_threshold_for(country),
            "faqs": SUPPLEMENTS_FAQ,
            "faq_jsonld": faq_jsonld(SUPPLEMENTS_FAQ),
            "page_title": "HanyFit Supplements",
        },
    )


def _variants_payload(product, country):
    """Sellable variants as plain dicts for the flavour/size picker script.

    Prices are formatted here (server side) so the browser never does currency
    maths, and a customer editing the page cannot change what they are charged
    -- the cart re-reads the price from the database anyway.
    """
    label = currency_label_for(country)
    out = []
    for variant in sorted(
        [v for v in product.variants.all() if v.is_active],
        key=lambda v: (v.display_order, v.pk),
    ):
        out.append(
            {
                "id": variant.pk,
                "flavor": variant.flavor,
                "size": variant.size_label,
                "price": money(variant.price_for(country), label),
                "compare": money(variant.compare_price_for(country), label)
                if variant.is_on_sale
                else "",
                "discount": variant.discount_percent,
                "stock": variant.stock,
                "available": variant.is_available,
                "servings": variant.servings or "",
                "per_serving": money(variant.price_per_serving_for(country), label)
                if variant.price_per_serving
                else "",
            }
        )
    return out


@require_GET
def product_detail(request, slug):
    product = get_object_or_404(
        SupplementProduct.objects.active().with_related(), slug=slug,
    )
    country = geo.get_country(request)
    category_ids = [c.pk for c in product.categories.all()]
    related = list(
        _apply_sort(
            _base_queryset().filter(categories__in=category_ids).exclude(pk=product.pk).distinct(),
            "popularity",
        )[:4]
    )
    primary_category = next(iter(product.categories.all()), None)
    return render(
        request,
        "supplements/product_detail.html",
        {
            "product": product,
            "variants": _variants_payload(product, country),
            "default_variant": product.default_variant,
            "related": related,
            "primary_category": primary_category,
            "nav_categories": _store_nav(),
            "page_title": product.name,
        },
    )


@require_GET
def quick_view(request, slug):
    product = get_object_or_404(SupplementProduct.objects.active().with_related(), slug=slug)
    country = geo.get_country(request)
    html = render_to_string(
        "supplements/_quickview.html",
        {
            "product": product,
            "variants": _variants_payload(product, country),
            "default_variant": product.default_variant,
            "currency_label": currency_label_for(country),
            "store_country": country,
        },
        request=request,
    )
    return JsonResponse({"html": html})


# ---------------------------------------------------------------------------
# Live search + card fragments
# ---------------------------------------------------------------------------

@require_GET
def suggest(request):
    """Type-ahead for the search box: a few products and categories."""
    text = (request.GET.get("q") or "").strip()
    if len(text) < 2:
        return JsonResponse({"products": [], "categories": []})

    country = geo.get_country(request)
    label = currency_label_for(country)
    queryset = search_products(_base_queryset(), text)
    items = []
    for product in _apply_sort(queryset, "popularity")[:6]:
        items.append(
            {
                "name": product.name,
                "brand": product.brand.name if product.brand else "",
                "url": product.get_absolute_url(),
                "image": product.image_url,
                "price": money(product.price_from_for(country), label),
            }
        )

    categories = [
        {"name": c.name, "url": c.get_absolute_url(), "icon": c.icon}
        for c in Category.objects.filter(is_active=True, name__icontains=text)[:3]
    ]
    return JsonResponse({"products": items, "categories": categories})


@require_GET
def cards(request):
    """HTML cards for a list of slugs (powers the wishlist and recently-viewed
    strips, which live in the visitor's browser because there is no login)."""
    slugs = [s for s in (request.GET.get("slugs") or "").split(",") if s][:24]
    found = {p.slug: p for p in _base_queryset().filter(slug__in=slugs)}
    ordered = [found[s] for s in slugs if s in found]
    html = render_to_string(
        "supplements/_cards.html", {"products": ordered}, request=request,
    )
    return JsonResponse({"html": html, "count": len(ordered)})


@require_GET
def wishlist(request):
    return render(
        request,
        "supplements/wishlist.html",
        {"nav_categories": _store_nav(), "page_title": "Wishlist"},
    )


# ---------------------------------------------------------------------------
# Order lookup without an account
# ---------------------------------------------------------------------------

_THROTTLE_LIMIT = 8
_THROTTLE_WINDOW = 15 * 60


def _client_key(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")
    return f"supp-track:{ip or 'unknown'}"


def _digits(value):
    return re.sub(r"\D", "", value or "")


@never_cache
def track_order(request):
    """Let a customer find their order with order number + phone, no account.

    Throttled per IP so the form cannot be used to guess order numbers.
    """
    error = ""
    if request.method == "POST":
        key = _client_key(request)
        attempts = cache.get(key, 0)
        if attempts >= _THROTTLE_LIMIT:
            error = "Too many attempts. Please wait a few minutes and try again."
        else:
            cache.set(key, attempts + 1, _THROTTLE_WINDOW)
            number = (request.POST.get("order_number") or "").strip().upper()
            phone = _digits(request.POST.get("phone"))
            order = Order.objects.filter(order_number=number).first()
            if order and len(phone) >= 8 and _digits(order.phone)[-9:] == phone[-9:]:
                return redirect(order.get_absolute_url())
            error = "We couldn't find an order with those details."
    return render(
        request,
        "supplements/track.html",
        {
            "error": error,
            "nav_categories": _store_nav(),
            "page_title": "Track your order",
        },
        status=200,
    )


# ---------------------------------------------------------------------------
# Cart
# ---------------------------------------------------------------------------

@require_POST
def cart_add(request):
    """Add one flavour/size to the shared bag.

    Accepts ``variant`` (an id) or, for products with a single sellable
    option, just ``slug``. JSON for fetch(), redirect for a plain form.
    """
    quantity = request.POST.get("quantity", 1)
    variant = None
    raw_variant = (request.POST.get("variant") or "").strip()
    slug = (request.POST.get("slug") or "").strip()

    if raw_variant.isdigit():
        variant = (
            SupplementVariant.objects.select_related("product")
            .filter(pk=int(raw_variant), product__is_active=True)
            .first()
        )
    elif slug:
        product = SupplementProduct.objects.active().with_related().filter(slug=slug).first()
        if product:
            options = product.available_variants
            if len(options) == 1:
                variant = options[0]
            elif options:
                return _json_or_redirect(
                    request, ok=False, message="Choose a flavour and size first.",
                    fallback=product.get_absolute_url(),
                )

    if variant is None:
        return _json_or_redirect(
            request, ok=False, message="That product is no longer available.",
            fallback="supplements:shop",
        )

    cart = get_cart(request)
    ok, message = cart.add_supplement(variant, quantity)

    event_id = ""
    if ok:
        price = variant.price_for(cart.country)
        event_id = tiktok.new_event_id()
        tiktok.send_event(
            tiktok.ADD_TO_CART,
            event_id=event_id,
            request=request,
            properties={
                "currency": cart.currency,
                "value": float(price),
                "content_type": "product",
                "contents": [
                    {
                        "content_id": variant.product.slug,
                        "content_type": "product",
                        "content_name": variant.product.name,
                        "quantity": int(quantity or 1),
                        "price": float(price),
                    }
                ],
            },
        )

    if _wants_json(request):
        return JsonResponse(
            {"ok": ok, "message": message, "event_id": event_id, "cart": cart.to_json()},
            status=200 if ok else 400,
        )
    return _json_or_redirect(
        request, ok=ok, message=message, fallback=variant.product.get_absolute_url(),
    )
