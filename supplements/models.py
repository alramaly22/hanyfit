"""Catalogue for the HanyFit Supplements store (protein, creatine, ...).

Design notes
------------
* Nothing here knows about customers or accounts: the store has no login.
  Buying goes through the shared session cart and checkout in ``store``.
* Prices are entered once, in EGP (the base currency), exactly like apparel
  and meals; ``store.pricing.convert_to_country`` converts for display.
* A product is the thing on the shelf ("Gold Whey"); a *variant* is what is
  actually sold and counted in stock ("Chocolate / 2 kg"). Price lives on the
  variant because a 5 lb tub and a 10 lb tub do not cost the same.
* Imagery is a path/URL string (see ``store.models.resolve_image``), because
  Vercel's filesystem is read-only.
"""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Min, Q
from django.urls import reverse
from django.utils import timezone

from store.models import resolve_image

ZERO = Decimal("0.00")


class Category(models.Model):
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True, max_length=90)
    icon = models.CharField(
        max_length=60,
        default="ri-capsule-fill",
        help_text="A Remix Icon class, e.g. ri-flashlight-fill (see remixicon.com).",
    )
    description = models.CharField(max_length=240, blank=True)
    display_order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("display_order", "name")
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("supplements:category", kwargs={"slug": self.slug})


class Brand(models.Model):
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True, max_length=90)
    logo = models.CharField(
        max_length=500, blank=True,
        help_text="Optional. Static path or full https:// URL.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("supplements:brand", kwargs={"slug": self.slug})

    @property
    def logo_url(self):
        return resolve_image(self.logo)


class SupplementQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def with_related(self):
        """Everything a listing card needs, in a constant number of queries."""
        return self.select_related("brand").prefetch_related("variants", "categories")


class SupplementProduct(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=220)
    brand = models.ForeignKey(
        Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name="products",
    )
    categories = models.ManyToManyField(Category, related_name="products", blank=True)

    short_description = models.CharField(max_length=240, blank=True)
    description = models.TextField(blank=True)
    how_to_use = models.TextField(blank=True, help_text="Directions / serving suggestion.")
    ingredients = models.TextField(blank=True, help_text="Supplement facts / ingredients.")
    search_keywords = models.CharField(
        max_length=300, blank=True,
        help_text="Extra words people may type, e.g. Arabic names: بروتين واي مكمل.",
    )

    image = models.CharField(max_length=500, help_text="Static path or full https:// URL.")
    image_2 = models.CharField(max_length=500, blank=True, help_text="Optional second image.")

    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_best_seller = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SupplementQuerySet.as_manager()

    class Meta:
        ordering = ("display_order", "-created_at")
        indexes = [models.Index(fields=["is_active", "display_order"])]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("supplements:product_detail", kwargs={"slug": self.slug})

    # -- images -----------------------------------------------------------

    @property
    def image_url(self):
        return resolve_image(self.image)

    @property
    def image_2_url(self):
        return resolve_image(self.image_2)

    # -- variants / price (all read from the prefetched cache) --------------

    def _live_variants(self):
        return [v for v in self.variants.all() if v.is_active]

    @property
    def available_variants(self):
        return [v for v in self._live_variants() if v.stock > 0]

    @property
    def in_stock(self):
        return bool(self.available_variants)

    @property
    def default_variant(self):
        """The variant a plain "Add to cart" on a card should buy: the cheapest
        one that is in stock, or ``None`` if the product is sold out."""
        options = self.available_variants
        return min(options, key=lambda v: (v.price, v.display_order, v.pk)) if options else None

    @property
    def needs_choice(self):
        """True when the buyer must pick a flavour/size before adding."""
        return len(self.available_variants) > 1

    def price_from_for(self, country):
        """Lowest price across sellable variants, in the visitor's currency."""
        pool = self.available_variants or self._live_variants()
        return min((v.price_for(country) for v in pool), default=ZERO)

    def compare_price_for_display_for(self, country):
        variant = self.default_variant
        return variant.compare_price_for(country) if variant and variant.is_on_sale else None

    @property
    def price_from(self):
        """Lowest price across sellable variants (falls back to any variant)."""
        pool = self.available_variants or self._live_variants()
        return min((v.price for v in pool), default=ZERO)

    @property
    def has_price_range(self):
        pool = self.available_variants or self._live_variants()
        return len({v.price for v in pool}) > 1

    @property
    def compare_price_for_display(self):
        """The struck-through "was" price of the variant shown as "from"."""
        variant = self.default_variant
        if variant and variant.is_on_sale:
            return variant.compare_at_price
        return None

    @property
    def is_on_sale(self):
        return any(v.is_on_sale for v in self.available_variants)

    @property
    def discount_percent(self):
        variant = self.default_variant
        return variant.discount_percent if variant else 0

    @property
    def is_new(self):
        return (timezone.now() - self.created_at).days < 30

    def flavors(self):
        """Distinct flavours in display order."""
        seen, out = set(), []
        for variant in sorted(self._live_variants(), key=lambda v: (v.display_order, v.pk)):
            if variant.flavor and variant.flavor not in seen:
                seen.add(variant.flavor)
                out.append(variant.flavor)
        return out

    def sizes(self):
        seen, out = set(), []
        for variant in sorted(self._live_variants(), key=lambda v: (v.display_order, v.pk)):
            if variant.size_label and variant.size_label not in seen:
                seen.add(variant.size_label)
                out.append(variant.size_label)
        return out


class SupplementVariant(models.Model):
    """One sellable combination of flavour and size, with its own price/stock."""

    product = models.ForeignKey(
        SupplementProduct, on_delete=models.CASCADE, related_name="variants",
    )
    flavor = models.CharField(max_length=60, blank=True, help_text="e.g. Chocolate. Blank if none.")
    size_label = models.CharField(max_length=40, blank=True, help_text="e.g. 2 kg, 5 lb, 300 g.")
    servings = models.PositiveIntegerField(null=True, blank=True)
    sku = models.CharField(max_length=60, blank=True)

    price = models.DecimalField(
        "Price (EGP)", max_digits=10, decimal_places=2, validators=[MinValueValidator(ZERO)],
        help_text="In EGP (Egyptian pounds).",
    )
    compare_at_price = models.DecimalField(
        "Compare-at price (EGP)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(ZERO)],
        help_text="Original price (EGP), shown struck through. Leave empty if not on sale.",
    )
    # SAR price, typed by the owner in the dashboard (the field above is EGP).
    # Optional in the database only so older rows keep working: the dashboard
    # form asks for it, and the storefront falls back to converting EGP.
    price_sar = models.DecimalField(
        "Price (SAR)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(ZERO)],
        help_text="Price for customers in Saudi Arabia, in SAR.",
    )
    compare_at_price_sar = models.DecimalField(
        "Compare-at price (SAR)", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(ZERO)],
        help_text="Old price in SAR, shown struck through. Leave empty if not on sale.",
    )
    stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(
        "Alert at",
        default=5,
        help_text="The dashboard warns you when stock falls to this number or below. 0 turns the warning off.",
    )
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "id")
        constraints = [
            models.UniqueConstraint(
                fields=["product", "flavor", "size_label"], name="unique_supp_variant",
            )
        ]

    def __str__(self):
        return f"{self.product.name} - {self.label}" if self.label else self.product.name

    @property
    def label(self):
        return " · ".join(part for part in (self.flavor, self.size_label) if part)

    @property
    def full_name(self):
        return f"{self.product.name} - {self.label}" if self.label else self.product.name

    @property
    def is_available(self):
        return self.is_active and self.stock > 0

    @property
    def is_out(self):
        """Live and sold out."""
        return self.is_active and self.stock == 0

    @property
    def is_low(self):
        """Live, still sellable, but at or under the level the owner chose."""
        return (
            self.is_active
            and self.low_stock_threshold > 0
            and 0 < self.stock <= self.low_stock_threshold
        )

    def price_for(self, country):
        """Selling price for this visitor's country (EGP or SAR)."""
        from store.pricing import localized_price
        return localized_price(self.price, self.price_sar, country)

    def compare_price_for(self, country):
        from store.pricing import localized_price
        return localized_price(self.compare_at_price, self.compare_at_price_sar, country)

    def price_per_serving_for(self, country):
        if not self.servings:
            return None
        return (self.price_for(country) / self.servings).quantize(Decimal("0.01"))

    @property
    def is_on_sale(self):
        return bool(self.compare_at_price and self.compare_at_price > self.price)

    @property
    def discount_percent(self):
        if not self.is_on_sale:
            return 0
        return int(((self.compare_at_price - self.price) / self.compare_at_price) * 100)

    @property
    def price_per_serving(self):
        if self.servings:
            return (self.price / self.servings).quantize(Decimal("0.01"))
        return None


def search_products(queryset, text):
    """Case-insensitive search across name, brand, category, flavour and keywords.

    Every word must match somewhere (AND across words, OR across fields), so
    "gold whey choc" narrows instead of widening. Pure ORM, no extra
    dependencies, and fine for a catalogue of hundreds of products.
    """
    terms = [t for t in (text or "").replace(",", " ").split() if t][:6]
    for term in terms:
        queryset = queryset.filter(
            Q(name__icontains=term)
            | Q(brand__name__icontains=term)
            | Q(categories__name__icontains=term)
            | Q(short_description__icontains=term)
            | Q(search_keywords__icontains=term)
            | Q(variants__flavor__icontains=term)
            | Q(variants__size_label__icontains=term)
        )
    return queryset.distinct() if terms else queryset


def cheapest_price_annotation():
    """Annotation used for price sorting/filtering at the database level."""
    return Min("variants__price", filter=Q(variants__is_active=True))
