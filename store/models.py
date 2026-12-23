"""Data model for the HanyFit Sportswear store."""

import secrets
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

ZERO = Decimal("0.00")


def resolve_image(value):
    """Turn a stored image reference into a usable URL.

    Accepts an absolute URL (``https://cdn.example.com/tee.webp``), a root
    relative path (``/media/tee.webp``) or a path inside the static directory
    (``images/store/tee.webp``). This lets imagery live in the repo during
    development and move to a CDN later without a migration, which matters
    because Vercel's runtime filesystem is read-only.
    """
    if not value:
        return ""
    value = value.strip()
    if value.startswith(("http://", "https://", "//", "/")):
        return value
    try:
        return static(value)
    except ValueError:
        # Raised by ManifestStaticFilesStorage when the file is not collected.
        return ""


class SizeChoices(models.TextChoices):
    XS = "XS", "XS"
    S = "S", "S"
    M = "M", "M"
    L = "L", "L"
    XL = "XL", "XL"
    XXL = "XXL", "2XL"


class ProductCategory(models.Model):
    """A shelf in the apparel store: "Men", "Women", "Leggings", "Hoodies"...

    Two levels are supported on purpose (a top-level group such as *Women* and
    sub-categories under it such as *Leggings*). That is what gym-wear
    shoppers browse by, and it keeps the storefront navigation to one row of
    tabs plus one row of chips instead of a tree. Owners create and reorder
    categories from the dashboard; nothing here is hard-coded.
    """

    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True, max_length=90)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        help_text="Leave empty for a top-level category (e.g. Men, Women).",
    )
    description = models.CharField(max_length=240, blank=True)
    cover_image = models.CharField(
        max_length=500,
        blank=True,
        help_text="Optional picture for the category tile. Upload one or paste a URL.",
    )
    icon = models.CharField(
        max_length=60,
        default="ri-t-shirt-2-line",
        help_text="Remix Icon class shown when there is no cover picture.",
    )
    display_order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("display_order", "name")
        verbose_name_plural = "product categories"

    def __str__(self):
        return self.full_name

    def get_absolute_url(self):
        return reverse("store_category", kwargs={"slug": self.slug})

    @property
    def full_name(self):
        return f"{self.parent.name} › {self.name}" if self.parent_id else self.name

    @property
    def cover_image_url(self):
        return resolve_image(self.cover_image)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.parent_id and self.parent_id == self.pk:
            raise ValidationError({"parent": "A category cannot be its own parent."})
        if self.parent_id and self.parent.parent_id:
            raise ValidationError(
                {"parent": "Categories only go two levels deep. Pick a top-level category."}
            )
        if self.pk and self.parent_id and self.children.exists():
            raise ValidationError(
                {"parent": "This category already has sub-categories, so it must stay top-level."}
            )


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def with_variants(self):
        """Prefetch variants to avoid an N+1 query on listing pages."""
        return self.prefetch_related("variants")


class Product(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=220)
    description = models.TextField(blank=True)

    price = models.DecimalField(
        "Price (EGP)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(ZERO)],
        help_text="Price for customers in Egypt, in Egyptian pounds.",
    )
    # Optional "was" price, shown struck through to signal a discount.
    compare_at_price = models.DecimalField(
        "Compare-at price (EGP)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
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

    categories = models.ManyToManyField(
        ProductCategory,
        related_name="products",
        blank=True,
        help_text="Where shoppers will find it. A product can sit in several (e.g. Women and Leggings).",
    )
    badge = models.CharField(
        max_length=24,
        blank=True,
        help_text="Optional ribbon on the picture, e.g. New, Bestseller, Limited.",
    )
    details = models.TextField(
        blank=True,
        help_text="Fabric, fit and care. Shown under the description.",
    )

    front_image = models.CharField(
        max_length=500,
        help_text="Upload a picture or paste a full https:// URL.",
    )
    back_image = models.CharField(
        max_length=500,
        blank=True,
        help_text="Optional second image, revealed on hover.",
    )

    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ("display_order", "-created_at")
        indexes = [
            models.Index(fields=["is_active", "display_order"]),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("product_detail", kwargs={"slug": self.slug})

    @property
    def is_new(self):
        return (timezone.now() - self.created_at).days < 21

    @property
    def front_image_url(self):
        return resolve_image(self.front_image)

    @property
    def back_image_url(self):
        return resolve_image(self.back_image)

    def price_for(self, country):
        """Selling price for this visitor's country (EGP or SAR)."""
        from .pricing import localized_price
        return localized_price(self.price, self.price_sar, country)

    def compare_price_for(self, country):
        """Struck-through "was" price for this visitor's country."""
        from .pricing import localized_price
        return localized_price(self.compare_at_price, self.compare_at_price_sar, country)

    @property
    def is_on_sale(self):
        return bool(self.compare_at_price and self.compare_at_price > self.price)

    @property
    def discount_percent(self):
        if not self.is_on_sale:
            return 0
        saved = self.compare_at_price - self.price
        return int((saved / self.compare_at_price) * 100)

    def available_variants(self):
        """In-stock variants, ordered smallest size first."""
        order = {size: index for index, size in enumerate(SizeChoices.values)}
        variants = [v for v in self.variants.all() if v.is_available]
        return sorted(variants, key=lambda v: order.get(v.size, 99))

    @property
    def in_stock(self):
        return any(v.is_available for v in self.variants.all())


class ProductVariant(models.Model):
    """A single sellable size of a product, with its own stock count."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
    )
    size = models.CharField(max_length=5, choices=SizeChoices.choices)
    stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(
        "Alert at",
        default=5,
        help_text="The dashboard warns you when stock falls to this number or below. 0 turns the warning off.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        # One row per product/size, enforced by the database rather than by
        # convention, so a duplicate cannot be created through the admin.
        constraints = [
            models.UniqueConstraint(
                fields=["product", "size"],
                name="unique_product_size",
            )
        ]
        ordering = ("product", "size")

    def __str__(self):
        return f"{self.product.name} - {self.size}"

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


def generate_order_number():
    """Human-friendly, non-sequential order reference.

    Non-sequential on purpose: a guessable /order/12/ would let anyone page
    through other customers' orders.
    """
    stamp = timezone.now().strftime("%y%m%d")
    return f"HA-{stamp}-{secrets.token_hex(3).upper()}"


class CountryChoices(models.TextChoices):
    """Countries the store currently ships to. Keep in sync with
    settings.STORE_COUNTRIES -- this is the DB-level record of the choice,
    that dict is the pricing/shipping configuration for it."""

    EG = "EG", "Egypt"
    SA = "SA", "Saudi Arabia"


class Order(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash on delivery"
        ONLINE = "online", "Online payment"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"

    class OrderStatus(models.TextChoices):
        NEW = "new", "New"
        CONFIRMED = "confirmed", "Confirmed"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    order_number = models.CharField(
        max_length=32,
        unique=True,
        default=generate_order_number,
        editable=False,
    )
    # Unguessable token used in the "thank you" URL so a customer can see their
    # own order without an account, and nobody else's.
    access_token = models.CharField(
        max_length=64,
        default=secrets.token_urlsafe,
        editable=False,
        db_index=True,
    )

    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    country = models.CharField(
        max_length=2,
        choices=CountryChoices.choices,
        default=CountryChoices.EG,
    )
    # Required for Egypt (a governorate picked from GOVERNORATES in
    # store/forms.py), left blank for Saudi Arabia, which only asks for a
    # free-form city + address. See CheckoutForm.clean().
    governorate = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100)
    address = models.TextField()
    notes = models.TextField(blank=True)

    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices)
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )
    order_status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.NEW,
    )

    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO)
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=8, default="EGP")

    # --- HanyFit Meals ----------------------------------------------------
    # Blank/null for every existing (apparel) order. Populated only when the
    # cart contains at least one meal line. Kept on Order itself rather than
    # a parallel "MealOrder" table -- see the implementation report for why.
    delivery_date = models.DateField(null=True, blank=True)
    delivery_slot = models.ForeignKey(
        "meals.DeliverySlot", on_delete=models.SET_NULL, null=True, blank=True,
    )
    coupon = models.ForeignKey(
        "meals.Coupon", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="orders",
    )
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO)
    # Set only for the one Order created to collect payment for a
    # Subscription (see meals/views.py::_start_subscription_payment). Such an
    # Order has no OrderItem rows of its own -- the Subscription is the
    # record of what was bought; this Order exists purely so the existing
    # Fawaterk invoice/webhook machinery has something to attach to.
    subscription = models.OneToOneField(
        "meals.Subscription", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="payment_order",
    )

    # --- Fawaterk bookkeeping -------------------------------------------
    fawaterk_invoice_id = models.CharField(max_length=64, blank=True, db_index=True)
    fawaterk_invoice_key = models.CharField(max_length=128, blank=True)
    fawaterk_payment_method = models.CharField(max_length=64, blank=True)
    fawaterk_reference = models.CharField(max_length=128, blank=True)
    payment_error = models.TextField(blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    # --- Tracking -------------------------------------------------------
    # Shared between the browser pixel and the Events API call so TikTok can
    # deduplicate the two reports of the same purchase.
    tiktok_event_id = models.CharField(max_length=64, blank=True, editable=False)
    tiktok_purchase_sent = models.BooleanField(default=False, editable=False)

    session_key = models.CharField(max_length=64, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["payment_status", "-created_at"]),
            models.Index(fields=["order_status", "-created_at"]),
        ]
        permissions = [
            # Gate for the custom /dashboard/ (see store/dashboard.py). Kept
            # as its own permission rather than reusing is_staff, so the
            # client's dashboard login can never also open /admin/.
            ("access_dashboard", "Can access the store dashboard"),
        ]

    def __str__(self):
        return f"{self.order_number} - {self.full_name}"

    def get_absolute_url(self):
        return reverse(
            "order_detail",
            kwargs={"order_number": self.order_number, "token": self.access_token},
        )

    @property
    def is_paid(self):
        return self.payment_status == self.PaymentStatus.PAID

    @property
    def requires_payment(self):
        return self.payment_method == self.PaymentMethod.ONLINE and not self.is_paid

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def has_meal_items(self):
        return any(item.item_type == OrderItem.ItemType.MEAL for item in self.items.all())

    @property
    def has_apparel_items(self):
        return any(item.item_type == OrderItem.ItemType.APPAREL for item in self.items.all())

    @property
    def has_supplement_items(self):
        return any(item.item_type == OrderItem.ItemType.SUPPLEMENT for item in self.items.all())

    def mark_paid(self, *, invoice_id="", invoice_key="", method="", reference=""):
        """Flag the order as paid. Safe to call more than once.

        Returns True only the first time, so callers can trigger side effects
        (Events API purchase, confirmation email) exactly once even though
        Fawaterk may deliver the same webhook several times.
        """
        if self.payment_status == self.PaymentStatus.PAID:
            return False

        self.payment_status = self.PaymentStatus.PAID
        self.paid_at = timezone.now()
        self.payment_error = ""
        if self.order_status == self.OrderStatus.NEW:
            self.order_status = self.OrderStatus.CONFIRMED
        if invoice_id:
            self.fawaterk_invoice_id = str(invoice_id)
        if invoice_key:
            self.fawaterk_invoice_key = invoice_key
        if method:
            self.fawaterk_payment_method = method
        if reference:
            self.fawaterk_reference = reference
        self.save(
            update_fields=[
                "payment_status",
                "paid_at",
                "payment_error",
                "order_status",
                "fawaterk_invoice_id",
                "fawaterk_invoice_key",
                "fawaterk_payment_method",
                "fawaterk_reference",
                "updated_at",
            ]
        )
        return True

    def mark_failed(self, reason="", *, status=None):
        """Record a declined or cancelled payment without destroying the order."""
        if self.payment_status == self.PaymentStatus.PAID:
            # A late failure notification must never unpay a paid order.
            return False
        self.payment_status = status or self.PaymentStatus.FAILED
        self.payment_error = (reason or "")[:1000]
        self.save(update_fields=["payment_status", "payment_error", "updated_at"])
        return True

    def release_stock(self):
        """Return reserved stock/capacity to inventory (used when a payment fails).

        Covers apparel (ProductVariant.stock), HanyFit Supplements
        (SupplementVariant.stock) and HanyFit Meals (daily delivery capacity). The meals side is released via a local import to
        avoid a module-level import cycle (meals.models already imports from
        store.models).
        """
        for item in self.items.all():
            if item.variant_id:
                ProductVariant.objects.filter(pk=item.variant_id).update(
                    stock=models.F("stock") + item.quantity
                )
            if item.supplement_variant_id:
                from supplements.models import SupplementVariant

                SupplementVariant.objects.filter(pk=item.supplement_variant_id).update(
                    stock=models.F("stock") + item.quantity
                )

        if self.delivery_date and self.has_meal_items:
            from meals.services.availability import release_order_reservations

            release_order_reservations(self)


class OrderItem(models.Model):
    class ItemType(models.TextChoices):
        APPAREL = "apparel", "Apparel"
        MEAL = "meal", "Meal"
        # HanyFit Supplements (protein, creatine, ...). The flavour/size the
        # customer picked is baked into ``product_name`` ("Gold Whey -
        # Chocolate · 2 kg") rather than ``size``, which is a 5-char apparel
        # field.
        SUPPLEMENT = "supplement", "Supplement"
        # One synthetic line item on the Order created purely to collect
        # payment for a Subscription (see meals/views.py::_start_subscription_payment
        # and store/services/fawaterk.py::create_invoice, which requires at
        # least one cart item). The Subscription row is the real record of
        # what was bought; this exists so Fawaterk's invoice payload has
        # something to itemise.
        SUBSCRIPTION = "subscription", "Subscription"

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    item_type = models.CharField(
        max_length=12, choices=ItemType.choices, default=ItemType.APPAREL, db_index=True,
    )
    # SET_NULL rather than CASCADE: deleting a discontinued product must not
    # erase the historical orders that contain it.
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    # Only set when item_type == MEAL. SET_NULL so a discontinued meal does
    # not erase historical orders, matching the "product" field above.
    meal = models.ForeignKey(
        "meals.Meal",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    # Only set when item_type == SUPPLEMENT. SET_NULL for the same reason as
    # ``product`` and ``meal`` above.
    supplement_variant = models.ForeignKey(
        "supplements.SupplementVariant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    # Snapshots, so the order stays accurate after a rename or a price change.
    product_name = models.CharField(max_length=200)
    product_image = models.CharField(max_length=500, blank=True)
    # Apparel-only. Blank for meal items (meals have no size).
    size = models.CharField(max_length=5, choices=SizeChoices.choices, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        if self.item_type == self.ItemType.MEAL:
            return f"{self.product_name} x {self.quantity}"
        return f"{self.product_name} ({self.size}) x {self.quantity}"

    @property
    def line_total(self):
        return (self.unit_price or ZERO) * self.quantity

    @property
    def image_url(self):
        return resolve_image(self.product_image)


class PageVisit(models.Model):
    """One row per page view, powering the visitor stats on /dashboard/.

    Deliberately privacy-conscious: no IP address, no raw user-agent string,
    no persistent cross-session identifier. ``session_key`` is Django's own
    session id (already set for every visitor, logged-in or not) and is only
    used to count *distinct* visitors within a time window -- it is never
    joined against an Order or a person.
    """

    DEVICE_CHOICES = [
        ("mobile", "Mobile"),
        ("tablet", "Tablet"),
        ("desktop", "Desktop"),
        ("other", "Other"),
    ]

    session_key = models.CharField(max_length=40, db_index=True)
    path = models.CharField(max_length=255)
    # Host only (e.g. "instagram.com"), never the full referring URL, so no
    # query strings or third-party tokens end up stored.
    referrer_host = models.CharField(max_length=255, blank=True)
    device_type = models.CharField(max_length=10, choices=DEVICE_CHOICES, default="other")
    # The store's own delivery-country selection (store/geo.py), not a
    # GeoIP lookup -- there is no IP address stored to look up.
    country = models.CharField(max_length=2, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["session_key", "path"]),
        ]

    def __str__(self):
        return f"{self.path} @ {self.created_at:%Y-%m-%d %H:%M}"


class WebhookEvent(models.Model):
    """Audit log of every gateway callback received.

    Kept for two reasons: reconciling disputes against what Fawaterk actually
    sent, and diagnosing signature failures without having to reproduce them.
    """

    SOURCE_CHOICES = [
        ("fawaterk_paid", "Fawaterk - paid"),
        ("fawaterk_failed", "Fawaterk - failed"),
        ("fawaterk_expired", "Fawaterk - expired"),
        ("fawaterk_refund", "Fawaterk - refund"),
        ("unknown", "Unknown"),
    ]

    source = models.CharField(max_length=32, choices=SOURCE_CHOICES, default="unknown")
    invoice_id = models.CharField(max_length=64, blank=True, db_index=True)
    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="webhook_events",
    )
    payload = models.JSONField(default=dict)
    signature_valid = models.BooleanField(default=False)
    processed = models.BooleanField(default=False)
    message = models.CharField(max_length=255, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-received_at",)
        verbose_name = "Webhook event"

    def __str__(self):
        return f"{self.source} #{self.invoice_id or '-'}"
