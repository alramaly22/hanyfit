"""robots.txt and sitemap.xml.

RECONSTRUCTED FILE -- the uploaded archive delivered this as 0 bytes (an
archive corruption). test_project/urls.py imports ``accounts_seo.robots_txt``
and ``accounts_seo.sitemap_xml`` unconditionally, so with the file empty the
whole URLconf failed to load and *every* page on the site 500'd -- this was
the single highest-priority fix, ahead of any optimization work.

No new dependency (e.g. django.contrib.sitemaps) is introduced: both views
are plain, cacheable HttpResponses, which keeps things simple for a site
this size and avoids adding an app that would need registering.

Cache note: both are wrapped in Django's page cache for a day. Neither
depends on request/session state, both are hit by crawlers repeatedly, and
each currently costs at least one DB query (sitemap) -- caching keeps that
off the hot path without adding a dependency (uses the existing DatabaseCache
already configured in settings.CACHES).
"""

from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET


# ---------------------------------------------------------------------------
# robots.txt
# ---------------------------------------------------------------------------
# Everything customer-account-specific or already marked
# `{% block robots %}noindex, nofollow{% endblock %}` in its template (cart,
# checkout, order pages, subscription management) is also kept out of the
# crawl here, so crawlers don't spend budget on pages that were never going
# to be indexed anyway and no order/subscription token ever shows up in
# Search Console.

# Search engines and AI assistants (ChatGPT, Claude, Perplexity, Gemini, Apple
# Intelligence...) can only recommend a shop they are allowed to read. They are
# welcomed by name here; the same private-path rules still apply to everyone.
_AI_AND_SEARCH_BOTS = (
    "Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User",
    "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai",
    "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot",
    "Applebot-Extended", "DuckAssistBot", "meta-externalagent", "CCBot",
)

_PRIVATE_RULES = """Disallow: /admin/
Disallow: /dashboard/
Disallow: /store/cart/
Disallow: /store/checkout/
Disallow: /store/order/
Disallow: /store/payment/
Disallow: /meals/subscribe/
Disallow: /meals/subscription/
Disallow: /meals/reviews/
Disallow: /supplements/track/
Disallow: /supplements/wishlist/
Disallow: /supplements/cart/
Disallow: /supplements/api/
"""

_ROBOTS_TEMPLATE = """User-agent: *
Allow: /

Disallow: /admin/
Disallow: /dashboard/
Disallow: /store/cart/
Disallow: /store/checkout/
Disallow: /store/order/
Disallow: /store/payment/
Disallow: /meals/subscribe/
Disallow: /meals/subscription/
Disallow: /meals/reviews/
Disallow: /supplements/track/
Disallow: /supplements/wishlist/
Disallow: /supplements/cart/
Disallow: /supplements/api/

Sitemap: {sitemap_url}
"""


@require_GET
@cache_page(60 * 60 * 24)
def robots_txt(request):
    sitemap_url = f"{settings.SITE_URL}{reverse('sitemap_xml')}"
    welcome = "".join(
        f"User-agent: {bot}\nAllow: /\n{_PRIVATE_RULES}\n" for bot in _AI_AND_SEARCH_BOTS
    )
    return HttpResponse(
        _ROBOTS_TEMPLATE.format(sitemap_url=sitemap_url).replace(
            "\nSitemap:", "\n" + welcome + "Sitemap:", 1
        ),
        content_type="text/plain",
    )


# ---------------------------------------------------------------------------
# sitemap.xml
# ---------------------------------------------------------------------------

# (url name, changefreq, priority) for every page that is meant to be
# indexed. Anything with its own `{% block robots %}noindex, nofollow{% endblock %}`
# (cart, checkout, order/*, dashboard/*) is deliberately left out -- listing
# a page here while it tells crawlers not to index it sends Google a mixed
# signal for no benefit.
_STATIC_PAGES = [
    ("index", "weekly", "1.0"),
    ("about", "monthly", "0.6"),
    ("pricing", "monthly", "0.7"),
    ("book", "monthly", "0.6"),
    ("protein", "monthly", "0.5"),
    ("calories", "monthly", "0.5"),
    ("proteinen", "monthly", "0.5"),
    ("caloriesen", "monthly", "0.5"),
    ("store", "daily", "0.8"),
    ("meals:home", "daily", "0.9"),
    ("meals:meal_list", "daily", "0.8"),
    ("meals:calculator", "monthly", "0.6"),
    ("supplements:home", "daily", "0.9"),
    ("supplements:shop", "daily", "0.8"),
    ("supplements:brands", "weekly", "0.5"),
]


def _url_entry(loc, lastmod=None, changefreq="weekly", priority="0.5"):
    entry = [
        "  <url>",
        f"    <loc>{loc}</loc>",
    ]
    if lastmod is not None:
        entry.append(f"    <lastmod>{lastmod.date().isoformat()}</lastmod>")
    entry.append(f"    <changefreq>{changefreq}</changefreq>")
    entry.append(f"    <priority>{priority}</priority>")
    entry.append("  </url>")
    return "\n".join(entry)


@require_GET
@cache_page(60 * 60)  # one hour: the owner adds products from the dashboard now
def sitemap_xml(request):
    # Imported here rather than at module level: accounts is loaded before
    # store/meals in INSTALLED_APPS (see settings.py), and importing their
    # models at import time would risk a circular/registry-not-ready import
    # depending on load order. By the time a request comes in the app
    # registry is always fully populated, so this is both safe and cheap.
    from meals.models import Meal
    from store.models import Product, ProductCategory
    from supplements.models import Category, SupplementProduct

    site_url = settings.SITE_URL.rstrip("/")
    now = timezone.now()

    entries = [
        _url_entry(f"{site_url}{reverse(name)}", now, changefreq, priority)
        for name, changefreq, priority in _STATIC_PAGES
    ]

    for product in Product.objects.filter(is_active=True).only(
        "slug", "updated_at"
    ):
        entries.append(
            _url_entry(
                f"{site_url}{product.get_absolute_url()}",
                product.updated_at,
                "weekly",
                "0.7",
            )
        )

    for meal in Meal.objects.filter(is_active=True).only("slug", "updated_at"):
        entries.append(
            _url_entry(
                f"{site_url}{meal.get_absolute_url()}",
                meal.updated_at,
                "weekly",
                "0.7",
            )
        )

    for apparel_category in ProductCategory.objects.filter(is_active=True).only("slug"):
        entries.append(
            _url_entry(f"{site_url}{apparel_category.get_absolute_url()}", now, "daily", "0.7")
        )

    for category in Category.objects.filter(is_active=True).only("slug"):
        entries.append(
            _url_entry(f"{site_url}{category.get_absolute_url()}", now, "daily", "0.8")
        )

    for supplement in SupplementProduct.objects.filter(is_active=True).only(
        "slug", "updated_at"
    ):
        entries.append(
            _url_entry(
                f"{site_url}{supplement.get_absolute_url()}",
                supplement.updated_at,
                "weekly",
                "0.7",
            )
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>"
    )
    return HttpResponse(xml, content_type="application/xml")


# ---------------------------------------------------------------------------
# llms.txt: a plain-language map of the site for AI assistants
# ---------------------------------------------------------------------------

@require_GET
@cache_page(60 * 60)
def llms_txt(request):
    """Markdown summary of what the site offers, written for language models.

    Built from the live catalogue (so it never goes stale) and from facts the
    site already states on its own pages; nothing here is invented.
    """
    from meals.models import Meal
    from store.models import Product, ProductCategory
    from supplements.models import Category, SupplementProduct

    base = settings.SITE_URL.rstrip("/")
    lines = [
        "# HANY by Coach Hany Masoud",
        "",
        "> Online fitness coaching, gym wear, sports supplements and healthy meal "
        "subscriptions, delivered across Egypt. Prices are in Egyptian pounds (EGP); "
        "apparel and coaching also serve Saudi Arabia (SAR).",
        "",
        "## Shops and services",
        f"- [Online coaching packages and pricing]({base}{reverse('pricing')}): personal coaching plans by Coach Hany Masoud.",
        f"- [HanyFit Sportswear, gym wear]({base}{reverse('store')}): men's and women's training clothes.",
        f"- [HanyFit Supplements]({base}{reverse('supplements:home')}): protein, creatine and other sports supplements, delivered in Egypt.",
        f"- [HanyFit Meals]({base}{reverse('meals:home')}): healthy meals and meal-plan subscriptions.",
        f"- [About Coach Hany]({base}{reverse('about')})",
        "",
    ]

    apparel_cats = list(ProductCategory.objects.filter(is_active=True).select_related("parent"))
    if apparel_cats:
        lines.append("## Gym wear categories")
        for c in apparel_cats:
            note = f": {c.description}" if c.description else ""
            lines.append(f"- [{c.full_name}]({base}{c.get_absolute_url()}){note}")
        lines.append("")

    supp_cats = list(Category.objects.filter(is_active=True))
    if supp_cats:
        lines.append("## Supplement categories")
        for c in supp_cats:
            note = f": {c.description}" if c.description else ""
            lines.append(f"- [{c.name}]({base}{c.get_absolute_url()}){note}")
        lines.append("")

    featured = list(SupplementProduct.objects.active().select_related("brand").order_by("-is_best_seller", "display_order")[:15])
    if featured:
        lines.append("## Popular supplements")
        for p in featured:
            brand = f" by {p.brand.name}" if p.brand else ""
            blurb = f": {p.short_description}" if p.short_description else ""
            lines.append(f"- [{p.name}]({base}{p.get_absolute_url()}){brand}{blurb}")
        lines.append("")

    pieces = list(Product.objects.active().order_by("display_order", "-created_at")[:15])
    if pieces:
        lines.append("## Gym wear")
        for p in pieces:
            blurb = f": {p.description[:110]}" if p.description else ""
            lines.append(f"- [{p.name}]({base}{p.get_absolute_url()}){blurb}")
        lines.append("")

    meals = list(Meal.objects.filter(is_active=True).order_by("display_order")[:10])
    if meals:
        lines.append("## Meals")
        for m in meals:
            lines.append(f"- [{m.name}]({base}{m.get_absolute_url()})")
        lines.append("")

    lines += [
        "## How buying works",
        "- No account is needed to browse or buy. Pay cash on delivery or by card online.",
        "- Gym wear: delivery in 2 to 5 days; exchanges within 14 days if unworn with tags on.",
        "- Supplements ship inside Egypt. Look up an order with its number and phone at "
        f"{base}{reverse('supplements:track')}.",
        "",
        "## Contact",
        f"- WhatsApp: https://wa.me/{settings.STORE_WHATSAPP_NUMBER}",
        "- Instagram: https://www.instagram.com/hany.masoud43",
        "",
        f"Sitemap: {base}{reverse('sitemap_xml')}",
        f"Product feed (Google Merchant format): {base}{reverse('merchant_feed')}",
        "",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


# ---------------------------------------------------------------------------
# Google Merchant Center product feed (free product listings)
# ---------------------------------------------------------------------------

def _xml(text):
    from xml.sax.saxutils import escape

    return escape(str(text or ""))


@require_GET
@cache_page(60 * 60)
def merchant_feed(request):
    """RSS 2.0 feed in Google's product-data format.

    One <item> per sellable variant, grouped with ``g:item_group_id`` so Google
    shows a product with its sizes / flavours. Submit this URL in Merchant
    Center (Products > Feeds > scheduled fetch) to be eligible for free
    Google Shopping listings. Prices are the base EGP prices.
    """
    from store.models import Product
    from supplements.models import SupplementProduct

    base = settings.SITE_URL.rstrip("/")

    def absolute(url):
        return url if url.startswith("http") else f"{base}{url}"

    items = []
    for product in Product.objects.active().with_variants().prefetch_related("categories"):
        cats = {c.name.lower() for c in product.categories.all()}
        gender = "female" if cats & {"women", "woman", "womens", "ladies", "female"} else (
            "male" if cats & {"men", "man", "mens", "male"} else "unisex")
        for v in product.variants.all():
            if not v.is_active:
                continue
            items.append(
                "<item>"
                f"<g:id>A{product.pk}-{v.size}</g:id><g:item_group_id>A{product.pk}</g:item_group_id>"
                f"<title>{_xml(product.name)}</title>"
                f"<description>{_xml(product.description or product.name)}</description>"
                f"<link>{_xml(base + product.get_absolute_url())}</link>"
                f"<g:image_link>{_xml(absolute(product.front_image_url))}</g:image_link>"
                f"<g:availability>{'in_stock' if v.stock > 0 else 'out_of_stock'}</g:availability>"
                f"<g:price>{product.price:.2f} EGP</g:price>"
                + "<g:condition>new</g:condition><g:brand>HanyFit Sportswear</g:brand>"
                f"<g:size>{_xml(v.size)}</g:size><g:gender>{gender}</g:gender><g:age_group>adult</g:age_group>"
                "<g:google_product_category>1604</g:google_product_category>"
                "</item>"
            )

    for product in SupplementProduct.objects.active().with_related():
        for v in product.variants.all():
            if not v.is_active:
                continue
            title = f"{product.name} - {v.label}" if v.label else product.name
            items.append(
                "<item>"
                f"<g:id>S{v.pk}</g:id><g:item_group_id>S{product.pk}</g:item_group_id>"
                f"<title>{_xml(title)}</title>"
                f"<description>{_xml(product.short_description or product.description or product.name)}</description>"
                f"<link>{_xml(base + product.get_absolute_url())}</link>"
                f"<g:image_link>{_xml(absolute(product.image_url))}</g:image_link>"
                f"<g:availability>{'in_stock' if v.stock > 0 else 'out_of_stock'}</g:availability>"
                f"<g:price>{v.compare_at_price if v.is_on_sale else v.price:.2f} EGP</g:price>"
                + (f"<g:sale_price>{v.price:.2f} EGP</g:sale_price>" if v.is_on_sale else "")
                + "<g:condition>new</g:condition>"
                + (f"<g:brand>{_xml(product.brand.name)}</g:brand>" if product.brand else "<g:identifier_exists>no</g:identifier_exists>")
                + "<g:google_product_category>2890</g:google_product_category>"
                "</item>"
            )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel>'
        "<title>HANY shop</title>"
        f"<link>{_xml(base)}</link>"
        "<description>HanyFit Sportswear and HanyFit Supplements</description>"
        + "".join(items)
        + "</channel></rss>"
    )
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
