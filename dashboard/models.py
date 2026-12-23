"""Uploaded pictures, stored in the database.

Why the database: the site runs on Vercel, whose filesystem is read-only, and
the owner has no object-storage account. Keeping the (already shrunk) image in
Postgres lets the dashboard offer a real "upload a picture" button with no
extra service. Every image is re-encoded to WebP at a sensible size on the way
in (see ``dashboard.media``), so a product photo costs roughly 60-250 KB, and
the public URL is content-addressed and served with a one-year immutable cache
header, so each picture is fetched from the database once and then lives on
Vercel's edge cache and in the visitor's browser.
"""

from django.conf import settings
from django.db import models
from django.urls import reverse


class MediaAsset(models.Model):
    sha256 = models.CharField(max_length=64, unique=True, editable=False)
    data = models.BinaryField(editable=False)
    content_type = models.CharField(max_length=40, default="image/webp", editable=False)
    width = models.PositiveIntegerField(default=0, editable=False)
    height = models.PositiveIntegerField(default=0, editable=False)
    size = models.PositiveIntegerField(default=0, editable=False)
    original_name = models.CharField(max_length=200, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.original_name or self.sha256[:12]

    @property
    def extension(self):
        return {"image/webp": "webp", "image/png": "png", "image/jpeg": "jpg"}.get(
            self.content_type, "bin"
        )

    @property
    def url(self):
        return reverse("media_asset", kwargs={"pk": self.pk, "digest": self.sha256[:12], "ext": self.extension})


class DashboardAccess(models.Model):
    """Limits a dashboard user to the sections the owner ticked.

    A user with the dashboard permission but NO row here keeps full access
    (that is how existing client accounts behave). Superusers are the owner and
    are never limited. Only superusers can manage these rows.
    """

    SECTIONS = [
        ("overview", "Overview (sales numbers)"),
        ("orders", "Orders"),
        ("stock", "Stock alerts"),
        ("apparel", "Sportswear (products, categories)"),
        ("supplements", "Supplements (products, brands, categories)"),
        ("meals", "HanyFit Meals (meals, subscriptions, coupons, slots)"),
        ("media", "Media library"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="dashboard_access")
    sections = models.CharField(max_length=200, blank=True, help_text="Comma separated section keys.")
    created_at = models.DateTimeField(auto_now_add=True)

    def allowed(self):
        valid = {k for k, _ in self.SECTIONS}
        return {s for s in self.sections.split(",") if s in valid}

    def set_allowed(self, keys):
        valid = [k for k, _ in self.SECTIONS]
        self.sections = ",".join(k for k in valid if k in set(keys))

    def __str__(self):
        return f"{self.user} -> {self.sections or 'nothing'}"
