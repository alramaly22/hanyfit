"""Declarative description of everything the owner can manage.

Adding a new editable thing to the dashboard is one ``Resource(...)`` entry at
the bottom of this file: the generic list / create / edit / delete / quick-edit
views, the navigation and the command palette all read from here, so every
section looks and behaves the same.
"""

from dataclasses import dataclass, field
from typing import Callable, Optional

from django.db.models import Count, Exists, F, OuterRef, Q, Sum
from django.db.models.functions import Coalesce
from django.urls import reverse

from meals import models as meals_models
from store import models as store_models
from supplements import models as supp_models


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------

@dataclass
class Column:
    label: str
    value: object                      # attribute name or callable(obj)
    kind: str = "text"                 # text|title|money|bool|badge|number|date|stock|tags|image
    sort: str = ""                     # ORM field to order by when the header is clicked
    toggle: bool = False               # kind=bool: clickable switch
    quick_edit: bool = False           # kind=number: editable in place
    thumb: object = None               # kind=title: attr/callable returning an image URL
    sub: object = None                 # kind=title: attr/callable for the muted second line
    badges: dict = field(default_factory=dict)   # kind=badge: value -> css tone
    name: str = ""                     # field name used by toggle / quick_edit

    def get(self, obj):
        v = self.value
        return v(obj) if callable(v) else getattr(obj, v, "")


@dataclass
class Filter:
    param: str
    label: str
    choices: object                    # list of (value, label) or callable() -> list
    apply: Callable                    # (queryset, value) -> queryset

    def options(self):
        return list(self.choices() if callable(self.choices) else self.choices)


@dataclass
class Inline:
    model: object
    fk_name: str
    fields: list
    title: str
    help: str = ""
    extra: int = 3
    initial: Optional[Callable] = None  # callable(parent_or_None) -> list of dict
    skip_if_blank: tuple = ()           # a NEW row with any of these empty is ignored
    required_msg: str = ""              # when set, at least one real row must be saved



@dataclass
class Resource:
    key: str
    model: object
    group: str                         # apparel | supplements | meals
    plural: str
    singular: str
    icon: str
    columns: list
    fieldsets: list                    # [(title, [field names], optional help)]
    search: list = field(default_factory=list)
    filters: list = field(default_factory=list)
    inlines: list = field(default_factory=list)
    image_fields: list = field(default_factory=list)
    ordering: tuple = ("-pk",)
    queryset: Optional[Callable] = None
    public_url: Optional[Callable] = None
    allow_create: bool = True
    allow_delete: bool = True
    bulk_active: bool = True           # offer Activate / Hide bulk actions
    blurb: str = ""
    summary: Optional[Callable] = None  # callable(queryset) -> [(label, value, tone)]
    label_field: str = "name"          # used in toasts / delete confirm
    help_slug_from: str = "name"       # slug is generated from this when left blank
    widget_attrs: dict = field(default_factory=dict)

    # -- helpers -----------------------------------------------------------
    def get_queryset(self):
        qs = self.queryset() if self.queryset else self.model.objects.all()
        return qs

    def list_url(self):
        return reverse("dash_list", args=[self.key])

    def new_url(self):
        return reverse("dash_new", args=[self.key])

    def edit_url(self, obj):
        return reverse("dash_edit", args=[self.key, obj.pk])

    def has_field(self, name):
        return any(f.name == name for f in self.model._meta.get_fields() if hasattr(f, "attname"))

    def label_of(self, obj):
        value = getattr(obj, self.label_field, obj)
        return str(value() if callable(value) else value)


# --------------------------------------------------------------------------
# Small helpers used by several resources
# --------------------------------------------------------------------------

class StockCell(int):
    """Total stock that also remembers whether any single size/flavour is low."""
    low = False


def _stock_total(obj):
    live = [v for v in obj.variants.all() if v.is_active]
    cell = StockCell(sum(v.stock for v in live))
    cell.low = any(v.is_low for v in live)
    return cell


def _names(qs_attr):
    def get(obj):
        return [c.name for c in getattr(obj, qs_attr).all()]
    return get


def _money(value):
    return value


def _category_choices_apparel():
    return [(c.pk, c.full_name) for c in store_models.ProductCategory.objects.select_related("parent")]


def _category_choices_supp():
    return [(c.pk, c.name) for c in supp_models.Category.objects.all()]


def _brand_choices():
    return [(b.pk, b.name) for b in supp_models.Brand.objects.all()]


ACTIVE_FILTER = Filter(
    "active", "Visibility", [("1", "Visible"), ("0", "Hidden")],
    lambda qs, v: qs.filter(is_active=(v == "1")),
)


def _stock_filter(qs, value):
    """Low means *some* size/flavour is at or under the level the owner set."""
    variant_model = qs.model._meta.get_field("variants").related_model
    low_variants = variant_model.objects.filter(
        product=OuterRef("pk"), is_active=True, low_stock_threshold__gt=0,
        stock__gt=0, stock__lte=F("low_stock_threshold"),
    )
    qs = qs.annotate(_stock=Coalesce(Sum("variants__stock", filter=Q(variants__is_active=True)), 0))
    if value == "out":
        return qs.filter(_stock=0)
    if value == "low":
        return qs.filter(Exists(low_variants))
    return qs.filter(_stock__gt=0).exclude(Exists(low_variants))


STOCK_FILTER = Filter(
    "stock", "Stock", [("out", "Sold out"), ("low", "Running low"), ("ok", "In stock")], _stock_filter,
)


def _apparel_size_initial(parent):
    have = set(parent.variants.values_list("size", flat=True)) if parent and parent.pk else set()
    return [{"size": s} for s in store_models.SizeChoices.values if s not in have]


# --------------------------------------------------------------------------
# Resources
# --------------------------------------------------------------------------

RESOURCES = [
    # ======================= APPAREL =======================
    Resource(
        key="products",
        model=store_models.Product,
        group="apparel",
        plural="Products",
        singular="product",
        icon="ri-t-shirt-2-line",
        blurb="Gym wear for men and women: prices, pictures, sizes and stock.",
        queryset=lambda: store_models.Product.objects.prefetch_related("variants", "categories"),
        ordering=("display_order", "-created_at"),
        search=["name", "slug", "categories__name"],
        filters=[
            Filter("category", "Category", _category_choices_apparel,
                   lambda qs, v: qs.filter(categories__pk=v)),
            ACTIVE_FILTER, STOCK_FILTER,
        ],
        columns=[
            Column("Product", "name", "title", sort="name", thumb=lambda o: o.front_image_url,
                   sub=lambda o: ", ".join(c.name for c in o.categories.all()) or "No category"),
            Column("Price (EGP)", lambda o: o.price, "money", sort="price"),
            Column("Price (SAR)", lambda o: o.price_sar, "money"),
            Column("Stock", _stock_total, "stock"),
            Column("Visible", "is_active", "bool", toggle=True, name="is_active", sort="is_active"),
            Column("Featured", "is_featured", "bool", toggle=True, name="is_featured"),
            Column("Order", "display_order", "number", quick_edit=True, name="display_order", sort="display_order"),
        ],
        fieldsets=[
            ("Basics", ["name", "slug", "categories", "description", "details"], "Choose every category the product belongs to, e.g. Women and Leggings."),
            ("Price", ["price", "price_sar", "compare_at_price", "compare_at_price_sar"], "Type the price in pounds (EGP) AND in riyals (SAR). Fill the 'compare at' pair only for a sale: it shows as the struck-through old price."),
            ("Pictures", ["front_image", "back_image"], "The back picture appears when the shopper hovers (or taps Turn)."),
            ("Display", ["badge", "is_active", "is_featured", "display_order"], ""),
        ],
        image_fields=["front_image", "back_image"],
        inlines=[
            Inline(store_models.ProductVariant, "product", ["size", "stock", "low_stock_threshold", "is_active"],
                   "Sizes and stock",
                   "Type the quantity you have for each size you sell; sizes left empty are ignored. "
                   "\"Alert at\" is your own warning level: when a size drops to that number, the dashboard "
                   "tells you it is about to run out (0 = no warning).",
                   extra=0, initial=_apparel_size_initial, skip_if_blank=("stock",),
                   required_msg="Enter the quantity for at least one size, otherwise shoppers cannot buy this product."),
        ],
        public_url=lambda o: o.get_absolute_url(),
        summary=lambda qs: [
            ("Products", qs.count(), ""),
            ("Visible", qs.filter(is_active=True).count(), "good"),
            ("On sale", qs.filter(compare_at_price__isnull=False).count(), ""),
        ],
    ),
    Resource(
        key="categories",
        model=store_models.ProductCategory,
        group="apparel",
        plural="Categories",
        singular="category",
        icon="ri-layout-grid-line",
        blurb="The shelves shoppers browse: Men, Women, Leggings, Hoodies... Create as many as you like.",
        queryset=lambda: store_models.ProductCategory.objects.select_related("parent").annotate(
            n_products=Count("products", distinct=True)),
        ordering=("parent__display_order", "parent__name", "display_order", "name"),
        search=["name", "slug"],
        filters=[ACTIVE_FILTER],
        columns=[
            Column("Category", "name", "title", sort="name", thumb=lambda o: o.cover_image_url,
                   sub=lambda o: f"Inside {o.parent.name}" if o.parent_id else "Top-level"),
            Column("Products", lambda o: o.n_products, "number", sort="n_products"),
            Column("Visible", "is_active", "bool", toggle=True, name="is_active"),
            Column("Order", "display_order", "number", quick_edit=True, name="display_order", sort="display_order"),
        ],
        fieldsets=[
            ("Category", ["name", "slug", "parent", "description"], "Pick a parent to make this a sub-category (Women › Leggings)."),
            ("Look", ["cover_image", "icon"], "A cover picture makes the tile on the store page much stronger."),
            ("Display", ["is_active", "display_order"], ""),
        ],
        image_fields=["cover_image"],
        public_url=lambda o: o.get_absolute_url(),
    ),

    # ======================= SUPPLEMENTS =======================
    Resource(
        key="supplements",
        model=supp_models.SupplementProduct,
        group="supplements",
        plural="Products",
        singular="supplement",
        icon="ri-flask-line",
        blurb="Protein, creatine and more. Each flavour/size is its own row with its own price and stock.",
        queryset=lambda: supp_models.SupplementProduct.objects.select_related("brand").prefetch_related("variants", "categories"),
        ordering=("display_order", "-created_at"),
        search=["name", "slug", "brand__name", "search_keywords"],
        filters=[
            Filter("category", "Category", _category_choices_supp, lambda qs, v: qs.filter(categories__pk=v)),
            Filter("brand", "Brand", _brand_choices, lambda qs, v: qs.filter(brand__pk=v)),
            ACTIVE_FILTER, STOCK_FILTER,
        ],
        columns=[
            Column("Product", "name", "title", sort="name", thumb=lambda o: o.image_url,
                   sub=lambda o: o.brand.name if o.brand_id else "No brand"),
            Column("From (EGP)", lambda o: o.price_from, "money"),
            Column("Stock", _stock_total, "stock"),
            Column("Visible", "is_active", "bool", toggle=True, name="is_active", sort="is_active"),
            Column("Best seller", "is_best_seller", "bool", toggle=True, name="is_best_seller"),
            Column("Order", "display_order", "number", quick_edit=True, name="display_order", sort="display_order"),
        ],
        fieldsets=[
            ("Basics", ["name", "slug", "brand", "categories", "short_description"], ""),
            ("Details", ["description", "how_to_use", "ingredients", "search_keywords"], "Search keywords: extra words people type, e.g. Arabic names (بروتين، كرياتين)."),
            ("Pictures", ["image", "image_2"], ""),
            ("Display", ["is_active", "is_featured", "is_best_seller", "display_order"], ""),
        ],
        image_fields=["image", "image_2"],
        inlines=[
            Inline(supp_models.SupplementVariant, "product",
                   ["flavor", "size_label", "servings", "price", "price_sar", "compare_at_price", "compare_at_price_sar", "stock", "low_stock_threshold", "sku", "is_active"],
                   "Flavours and sizes",
                   "One row per thing you sell. Type the price in EGP and in SAR. Enter the quantity you have; "
                   "\"Alert at\" is the level where the dashboard warns you it is about to run out (0 = no warning).",
                   extra=2, skip_if_blank=("price",),
                   required_msg="Add at least one flavour/size with its prices (EGP and SAR) and quantity, otherwise shoppers cannot buy this product."),
        ],
        public_url=lambda o: o.get_absolute_url(),
        summary=lambda qs: [
            ("Products", qs.count(), ""),
            ("Visible", qs.filter(is_active=True).count(), "good"),
            ("Best sellers", qs.filter(is_best_seller=True).count(), ""),
        ],
    ),
    Resource(
        key="supplement-categories",
        model=supp_models.Category,
        group="supplements",
        plural="Categories",
        singular="category",
        icon="ri-layout-grid-line",
        blurb="Protein, Creatine, Pre-Workout... shown in the store's side rail and menu.",
        queryset=lambda: supp_models.Category.objects.annotate(n_products=Count("products", distinct=True)),
        ordering=("display_order", "name"),
        search=["name", "slug"],
        filters=[ACTIVE_FILTER],
        columns=[
            Column("Category", "name", "title", sort="name", sub=lambda o: o.description[:60]),
            Column("Products", lambda o: o.n_products, "number", sort="n_products"),
            Column("Visible", "is_active", "bool", toggle=True, name="is_active"),
            Column("Order", "display_order", "number", quick_edit=True, name="display_order", sort="display_order"),
        ],
        fieldsets=[
            ("Category", ["name", "slug", "description"], ""),
            ("Look", ["icon"], "A Remix Icon class, e.g. ri-flask-fill. Browse icons at remixicon.com."),
            ("Display", ["is_active", "display_order"], ""),
        ],
        public_url=lambda o: o.get_absolute_url(),
    ),
    Resource(
        key="brands",
        model=supp_models.Brand,
        group="supplements",
        plural="Brands",
        singular="brand",
        icon="ri-medal-line",
        blurb="The makers of your supplements. A logo is optional.",
        queryset=lambda: supp_models.Brand.objects.annotate(n_products=Count("products", distinct=True)),
        ordering=("name",),
        search=["name", "slug"],
        filters=[ACTIVE_FILTER],
        columns=[
            Column("Brand", "name", "title", sort="name", thumb=lambda o: o.logo_url),
            Column("Products", lambda o: o.n_products, "number", sort="n_products"),
            Column("Visible", "is_active", "bool", toggle=True, name="is_active"),
        ],
        fieldsets=[("Brand", ["name", "slug", "logo", "is_active"], "")],
        image_fields=["logo"],
        public_url=lambda o: o.get_absolute_url(),
    ),

    # ======================= MEALS =======================
    Resource(
        key="meals",
        model=meals_models.Meal,
        group="meals",
        plural="Meals",
        singular="meal",
        icon="ri-bowl-line",
        blurb="The meal catalogue: macros, price and daily capacity.",
        ordering=("display_order", "name"),
        search=["name", "slug", "ingredients"],
        filters=[
            ACTIVE_FILTER,
            Filter("goal", "Goal", lambda: meals_models.Meal._meta.get_field("goal").choices,
                   lambda qs, v: qs.filter(goal=v)),
            Filter("type", "Meal type", lambda: meals_models.Meal._meta.get_field("meal_type").choices,
                   lambda qs, v: qs.filter(meal_type=v)),
        ],
        columns=[
            Column("Meal", "name", "title", sort="name", thumb=lambda o: o.image_url if hasattr(o, "image_url") else "",
                   sub=lambda o: f"{o.get_goal_display()} · {o.get_meal_type_display()}"),
            Column("Price", "price", "money", sort="price"),
            Column("Calories", "calories", "number", sort="calories"),
            Column("Protein g", "protein_g", "number"),
            Column("Capacity / day", "daily_capacity", "number"),
            Column("Visible", "is_active", "bool", toggle=True, name="is_active"),
            Column("Order", "display_order", "number", quick_edit=True, name="display_order", sort="display_order"),
        ],
        fieldsets=[
            ("Meal", ["name", "slug", "description", "ingredients"], ""),
            ("Category", ["goal", "meal_type"], ""),
            ("Nutrition", ["calories", "protein_g", "carbs_g", "fat_g"], "Per serving."),
            ("Selling", ["price", "daily_capacity", "image"], "Daily capacity 0 means unlimited."),
            ("Display", ["is_active", "display_order"], ""),
        ],
        image_fields=["image"],
        public_url=lambda o: o.get_absolute_url(),
    ),
    Resource(
        key="coupons",
        model=meals_models.Coupon,
        group="meals",
        plural="Coupons",
        singular="coupon",
        icon="ri-coupon-3-line",
        blurb="Discount codes for meals and subscriptions.",
        ordering=("-created_at",),
        search=["code"],
        filters=[ACTIVE_FILTER],
        label_field="code",
        columns=[
            Column("Code", "code", "title", sort="code",
                   sub=lambda o: f"{o.discount_value}{'%' if o.discount_type == 'percent' else ' EGP'} off · {o.get_applies_to_display()}"),
            Column("Used", "times_used", "number", sort="times_used"),
            Column("Limit", lambda o: o.usage_limit if o.usage_limit is not None else "∞", "text"),
            Column("Expires", "expires_at", "date", sort="expires_at"),
            Column("Active", "is_active", "bool", toggle=True, name="is_active"),
        ],
        fieldsets=[
            ("Code", ["code", "is_active"], ""),
            ("Discount", ["discount_type", "discount_value", "max_discount_amount", "min_subtotal", "applies_to"], ""),
            ("Limits", ["expires_at", "usage_limit", "per_customer_limit"], "Leave blank for no limit."),
        ],
    ),
    Resource(
        key="delivery-slots",
        model=meals_models.DeliverySlot,
        group="meals",
        plural="Delivery slots",
        singular="delivery slot",
        icon="ri-truck-line",
        blurb="Which weekdays and time windows meals are delivered in.",
        ordering=("weekday", "start_time"),
        label_field="__str__",
        columns=[
            Column("Slot", lambda o: str(o), "title"),
            Column("Cut-off (h)", "cutoff_hours_before", "number"),
            Column("Active", "is_active", "bool", toggle=True, name="is_active"),
            Column("Order", "display_order", "number", quick_edit=True, name="display_order"),
        ],
        fieldsets=[("Slot", ["weekday", "start_time", "end_time", "cutoff_hours_before", "is_active", "display_order"], "")],
    ),
    Resource(
        key="closed-dates",
        model=meals_models.DeliveryClosedDate,
        group="meals",
        plural="Closed dates",
        singular="closed date",
        icon="ri-calendar-close-line",
        blurb="Days with no deliveries (holidays, travel).",
        ordering=("-date",),
        label_field="date",
        bulk_active=False,
        columns=[
            Column("Date", "date", "title", sort="date"),
            Column("Reason", "reason", "text"),
        ],
        fieldsets=[("Closed date", ["date", "reason"], "")],
    ),
    Resource(
        key="plan-prices",
        model=meals_models.SubscriptionPlanPrice,
        group="meals",
        plural="Plan prices",
        singular="plan price",
        icon="ri-price-tag-3-line",
        blurb="Subscription price per plan, goal and meals per day.",
        ordering=("plan_type", "goal", "meals_per_day"),
        label_field="__str__",
        columns=[
            Column("Plan", lambda o: str(o), "title"),
            Column("Price", "price", "money", sort="price"),
            Column("Active", "is_active", "bool", toggle=True, name="is_active"),
        ],
        fieldsets=[("Plan price", ["plan_type", "goal", "meals_per_day", "price", "is_active"], "")],
    ),
    Resource(
        key="reviews",
        model=meals_models.Review,
        group="meals",
        plural="Reviews",
        singular="review",
        icon="ri-star-smile-line",
        blurb="Customer ratings. Hide one to remove it from the site without deleting it.",
        queryset=lambda: meals_models.Review.objects.select_related("meal"),
        ordering=("-created_at",),
        allow_create=False,
        bulk_active=False,
        label_field="__str__",
        search=["meal__name", "comment"],
        columns=[
            Column("Meal", lambda o: o.meal.name, "title", sub=lambda o: (o.comment or "")[:70]),
            Column("Rating", "rating", "number", sort="rating"),
            Column("Hidden", "is_hidden", "bool", toggle=True, name="is_hidden"),
        ],
        fieldsets=[("Review", ["rating", "comment", "is_hidden"], "")],
    ),
]

BY_KEY = {r.key: r for r in RESOURCES}

GROUPS = [
    ("apparel", "Sportswear", "ri-t-shirt-2-line"),
    ("supplements", "Supplements", "ri-flask-line"),
    ("meals", "HanyFit Meals", "ri-restaurant-2-line"),
]


def resources_in(group):
    return [r for r in RESOURCES if r.group == group]
