"""Admin for the supplements catalogue, arranged around the owner's daily job:
add a product once, give it its flavours/sizes, then keep stock counts right."""

from django.contrib import admin
from django.utils.html import format_html

from .models import Brand, Category, SupplementProduct, SupplementVariant


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "display_order", "is_active")
    list_editable = ("display_order", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_editable = ("is_active",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


class SupplementVariantInline(admin.TabularInline):
    model = SupplementVariant
    extra = 1
    fields = (
        "flavor", "size_label", "servings", "sku", "price", "compare_at_price",
        "stock", "is_active", "display_order",
    )


@admin.register(SupplementProduct)
class SupplementProductAdmin(admin.ModelAdmin):
    list_display = (
        "thumbnail", "name", "brand", "price_from_display", "total_stock",
        "is_active", "is_featured", "is_best_seller", "display_order",
    )
    list_display_links = ("thumbnail", "name")
    list_filter = ("is_active", "is_featured", "is_best_seller", "brand", "categories")
    list_editable = ("is_active", "is_featured", "is_best_seller", "display_order")
    search_fields = ("name", "brand__name", "search_keywords")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("categories",)
    inlines = [SupplementVariantInline]
    readonly_fields = ("created_at", "updated_at", "image_preview")
    fieldsets = (
        (None, {"fields": ("name", "slug", "brand", "categories", "short_description")}),
        ("Details", {"fields": ("description", "how_to_use", "ingredients", "search_keywords")}),
        (
            "Images",
            {
                "fields": ("image", "image_2", "image_preview"),
                "description": (
                    "Use a path inside static (images/supplements/whey.webp) or a full "
                    "https:// URL. Vercel cannot store uploaded files, so images must be "
                    "committed to the repo or hosted on a CDN."
                ),
            },
        ),
        ("Visibility", {"fields": ("is_active", "is_featured", "is_best_seller", "display_order")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("brand").prefetch_related("variants")

    @admin.display(description="")
    def thumbnail(self, obj):
        url = obj.image_url
        if not url:
            return "—"
        return format_html('<img src="{}" alt="" style="height:44px;width:44px;object-fit:contain;">', url)

    @admin.display(description="Preview")
    def image_preview(self, obj):
        url = obj.image_url if obj.pk else ""
        if not url:
            return "—"
        return format_html('<img src="{}" alt="" style="max-height:180px;">', url)

    @admin.display(description="From (EGP)")
    def price_from_display(self, obj):
        return obj.price_from

    @admin.display(description="Stock")
    def total_stock(self, obj):
        total = sum(v.stock for v in obj.variants.all() if v.is_active)
        if total == 0:
            return format_html('<b style="color:#c0392b">{}</b>', "Sold out")
        if total <= 5:
            return format_html('<b style="color:#d68910">{}</b>', total)
        return total


@admin.register(SupplementVariant)
class SupplementVariantAdmin(admin.ModelAdmin):
    """Flat list so low stock can be scanned and fixed quickly."""

    list_display = ("product", "flavor", "size_label", "price", "stock", "is_active")
    list_editable = ("price", "stock", "is_active")
    list_filter = ("is_active", "product__brand")
    search_fields = ("product__name", "flavor", "sku")
    list_select_related = ("product",)
    ordering = ("stock", "product__name")
