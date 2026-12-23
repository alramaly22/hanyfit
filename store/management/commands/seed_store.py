"""Seed the store with sample products.

Useful for a fresh database or a staging deploy:

    python manage.py seed_store
    python manage.py seed_store --stock 25
    python manage.py seed_store --reset

Idempotent: running it twice does not create duplicates.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from store.models import Product, ProductVariant, SizeChoices

PRODUCTS = [
    {
        "name": "Signature Training Tee — Black",
        "slug": "signature-training-tee-black",
        "price": Decimal("450.00"),
        "compare_at_price": Decimal("550.00"),
        "description": (
            "Heavyweight 240gsm combed cotton with a boxy, slightly cropped cut "
            "that stays put through pressing and pulling. Ribbed collar that will "
            "not stretch out, and a print that survives the wash."
        ),
        "front_image": "images/store/black-front.webp",
        "back_image": "images/store/black-back.webp",
        "display_order": 1,
        "is_featured": True,
    },
    {
        "name": "Signature Training Tee — White",
        "slug": "signature-training-tee-white",
        "price": Decimal("450.00"),
        "compare_at_price": None,
        "description": (
            "The same heavyweight body as the black tee, in an off-white that does "
            "not go transparent under gym lighting. Pre-shrunk, so the size you "
            "order is the size you keep."
        ),
        "front_image": "images/store/white-front.webp",
        "back_image": "images/store/white-back.webp",
        "display_order": 2,
        "is_featured": False,
    },
    # --- more sample items so the shop and the stock alerts can be previewed.
    # They reuse the two tee photos as placeholders; swap the images in the
    # dashboard. "stock" overrides --stock for that product (small numbers
    # trigger the dashboard stock alerts).
    {
        "name": 'Oversized Gym Hoodie — Black',
        "slug": 'oversized-gym-hoodie-black',
        "price": Decimal("950.00"),
        "compare_at_price": Decimal("1150.00"),
        "description": 'Heavy fleece hoodie with a roomy hood and a soft brushed inside. Built for warm-ups and the ride home.',
        "front_image": "images/store/black-front.webp",
        "back_image": "images/store/black-back.webp",
        "display_order": 3,
        "is_featured": False,
        "stock": 3,
    },
    {
        "name": 'Oversized Gym Hoodie — White',
        "slug": 'oversized-gym-hoodie-white',
        "price": Decimal("950.00"),
        "compare_at_price": None,
        "description": 'The same heavy fleece in off-white. Holds its shape wash after wash.',
        "front_image": "images/store/white-front.webp",
        "back_image": "images/store/white-back.webp",
        "display_order": 4,
        "is_featured": False,
        "stock": 12,
    },
    {
        "name": 'Performance Tank — Black',
        "slug": 'performance-tank-black',
        "price": Decimal("380.00"),
        "compare_at_price": Decimal("450.00"),
        "description": 'Light, quick-drying tank with deep armholes for full range on pressing and pulling days.',
        "front_image": "images/store/black-front.webp",
        "back_image": "images/store/black-back.webp",
        "display_order": 5,
        "is_featured": True,
        "stock": 20,
    },
    {
        "name": 'Performance Tank — White',
        "slug": 'performance-tank-white',
        "price": Decimal("380.00"),
        "compare_at_price": None,
        "description": 'Breathable stretch fabric that stays cool through long sessions.',
        "front_image": "images/store/white-front.webp",
        "back_image": "images/store/white-back.webp",
        "display_order": 6,
        "is_featured": False,
        "stock": 2,
    },
    {
        "name": 'Training Shorts — Black',
        "slug": 'training-shorts-black',
        "price": Decimal("520.00"),
        "compare_at_price": Decimal("600.00"),
        "description": 'Lightweight shorts with a zip pocket and a no-ride-up inner lining.',
        "front_image": "images/store/black-front.webp",
        "back_image": "images/store/black-back.webp",
        "display_order": 7,
        "is_featured": False,
        "stock": 9,
    },
    {
        "name": 'Zip Training Jacket — Black',
        "slug": 'zip-training-jacket-black',
        "price": Decimal("1250.00"),
        "compare_at_price": Decimal("1500.00"),
        "description": 'Water-resistant shell with a full zip and two deep pockets. Easy to carry in a gym bag.',
        "front_image": "images/store/black-front.webp",
        "back_image": "images/store/black-back.webp",
        "display_order": 8,
        "is_featured": True,
        "stock": 0,
    },
    {
        "name": 'Compression Long Sleeve — White',
        "slug": 'compression-long-sleeve-white',
        "price": Decimal("600.00"),
        "compare_at_price": None,
        "description": 'Snug, stretchy top that keeps muscles warm and stays put under a hoodie.',
        "front_image": "images/store/white-front.webp",
        "back_image": "images/store/white-back.webp",
        "display_order": 9,
        "is_featured": False,
        "stock": 14,
    },
]

SIZES = [SizeChoices.S, SizeChoices.M, SizeChoices.L, SizeChoices.XL]


class Command(BaseCommand):
    help = "Create sample products with size variants and stock."

    def add_arguments(self, parser):
        parser.add_argument(
            "--stock",
            type=int,
            default=15,
            help="Stock to set for each size (default 15).",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing products first. Orders are preserved.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        stock = options["stock"]

        if options["reset"]:
            deleted, _ = Product.objects.all().delete()
            self.stdout.write(self.style.WARNING(f"Deleted {deleted} product rows."))

        for spec in PRODUCTS:
            per_product = spec.get("stock", stock)
            variants_spec = {size: per_product for size in SIZES}
            product, created = Product.objects.update_or_create(
                slug=spec["slug"],
                defaults={
                    "name": spec["name"],
                    "description": spec["description"],
                    "price": spec["price"],
                    "price_sar": Decimal(int(spec["price"] * Decimal("0.078"))),   # sample SAR price
                    "compare_at_price": spec["compare_at_price"],
                    "compare_at_price_sar": (
                        Decimal(int(spec["compare_at_price"] * Decimal("0.078")))
                        if spec["compare_at_price"] else None
                    ),
                    "front_image": spec["front_image"],
                    "back_image": spec["back_image"],
                    "display_order": spec["display_order"],
                    "is_featured": spec["is_featured"],
                    "is_active": True,
                },
            )

            for size, count in variants_spec.items():
                ProductVariant.objects.update_or_create(
                    product=product,
                    size=size,
                    defaults={"stock": count, "is_active": True},
                )

            verb = "Created" if created else "Updated"
            self.stdout.write(
                self.style.SUCCESS(
                    f"{verb} {product.name} with {len(variants_spec)} sizes."
                )
            )

        self.stdout.write("")
        self.stdout.write(
            "Product images are referenced as static paths. Add the files under "
            "accounts/static/images/store/ or edit each product in the admin and "
            "paste a full https:// CDN URL instead."
        )
