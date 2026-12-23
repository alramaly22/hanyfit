"""Create the supplement categories, and (with --demo) a few sample products.

    python manage.py seed_supplements          # categories only (safe, idempotent)
    python manage.py seed_supplements --demo   # + sample brands/products to preview the shop

The demo catalogue uses made-up brand names and the placeholder art in
static/images/supplements/. It exists so the storefront can be reviewed before
real products are entered; delete the demo rows from the admin when you go live.
Running either form twice never duplicates anything.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from supplements.models import Brand, Category, SupplementProduct, SupplementVariant

CATEGORIES = [
    # slug, name, icon, description
    ("protein", "Protein", "ri-cup-fill", "Whey, isolate and plant protein to hit your daily target."),
    ("creatine", "Creatine", "ri-flask-fill", "The most researched supplement for strength and power."),
    ("mass-gainers", "Mass Gainers", "ri-scales-3-fill", "Calorie-dense formulas for lean mass."),
    ("pre-workout", "Pre-Workout", "ri-flashlight-fill", "Energy, focus and pump before you train."),
    ("fat-burners", "Fat Burners", "ri-fire-fill", "Support your cut alongside diet and training."),
    ("amino-recovery", "Amino & Recovery", "ri-heart-pulse-fill", "BCAAs, EAAs and recovery aids."),
    ("vitamins-health", "Vitamins & Health", "ri-capsule-fill", "Daily essentials for general health."),
    ("omega-fish-oil", "Fish Oil & Omegas", "ri-drop-fill", "Heart, joint and brain support."),
    ("womens-products", "Women's Products", "ri-women-fill", "Formulas chosen with women's goals in mind."),
    ("joint-support", "Joint Support", "ri-body-scan-fill", "Keep your joints moving under heavy training."),
    ("sleep-aids", "Sleep Aids", "ri-moon-fill", "Wind down and recover better overnight."),
    ("snacks", "Snacks", "ri-cake-3-fill", "Protein bars and healthy snacks."),
    ("accessories", "Accessories", "ri-goblet-fill", "Shakers, belts, straps and gym essentials."),
]

BRANDS = [("iron-lab", "Iron Lab"), ("pure-core", "Pure Core")]

# slug, name, brand, categories, short, image, keywords, flags, variants
# variant = (flavor, size_label, servings, price, compare_at, stock)
DEMO = [
    ("demo-whey-gold", "Whey Gold Protein", "iron-lab", ["protein"],
     "24 g protein per scoop, fast absorbing, mixes smooth.", "images/supplements/whey.svg",
     "بروتين واي مكمل protein whey", {"best": True, "featured": True},
     [("Chocolate", "2 kg", 66, "2450", "2750", 14), ("Vanilla", "2 kg", 66, "2450", None, 9),
      ("Chocolate", "4 kg", 132, "4600", "5100", 6), ("Strawberry", "2 kg", 66, "2450", None, 0)]),
    ("demo-isolate-clean", "Clean Isolate", "pure-core", ["protein", "womens-products"],
     "Low-lactose whey isolate. 27 g protein, minimal carbs and fat.", "images/supplements/isolate.svg",
     "ايزوليت بروتين isolate", {"best": True},
     [("Vanilla", "1.8 kg", 60, "3200", None, 11), ("Cookies", "1.8 kg", 60, "3200", None, 7)]),
    ("demo-mass-xl", "Mass XL Gainer", "iron-lab", ["mass-gainers"],
     "1,250 kcal per serving for hard gainers.", "images/supplements/mass.svg",
     "ماس جينر زيادة وزن gainer", {},
     [("Chocolate", "5 kg", 16, "1950", "2200", 8), ("Banana", "5 kg", 16, "1950", None, 5)]),
    ("demo-creatine-mono", "Creatine Monohydrate", "pure-core", ["creatine"],
     "Pure micronised creatine monohydrate. 5 g per serving.", "images/supplements/creatine.svg",
     "كرياتين creatine monohydrate", {"best": True, "featured": True},
     [("", "300 g", 60, "650", None, 30), ("", "500 g", 100, "980", "1100", 18)]),
    ("demo-preworkout-rage", "Rage Pre-Workout", "iron-lab", ["pre-workout"],
     "Clean energy and laser focus. 300 mg caffeine per serving.", "images/supplements/preworkout.svg",
     "بري ورك اوت pre workout طاقة", {"featured": True},
     [("Fruit Punch", "300 g", 30, "1150", None, 12), ("Blue Raz", "300 g", 30, "1150", None, 4)]),
    ("demo-bcaa-recover", "BCAA Recover 2:1:1", "pure-core", ["amino-recovery"],
     "Amino acids to support recovery between sessions.", "images/supplements/bcaa.svg",
     "بي سي ايه ايه امينو bcaa", {},
     [("Watermelon", "400 g", 40, "720", None, 10)]),
    ("demo-multivitamin", "Daily Multivitamin", "pure-core", ["vitamins-health", "womens-products"],
     "A complete daily multivitamin for active people.", "images/supplements/vitamins.svg",
     "فيتامينات multivitamin", {},
     [("", "60 tablets", 60, "420", None, 25)]),
    ("demo-omega3", "Omega-3 Fish Oil", "iron-lab", ["omega-fish-oil", "joint-support"],
     "High-strength EPA and DHA softgels.", "images/supplements/omega.svg",
     "اوميجا 3 زيت سمك omega fish oil", {},
     [("", "90 softgels", 45, "540", "600", 20)]),
    ("demo-burner", "Thermo Burn", "iron-lab", ["fat-burners"],
     "Thermogenic support for your cutting phase.", "images/supplements/fatburner.svg",
     "حارق دهون fat burner", {},
     [("", "90 capsules", 45, "690", None, 13)]),
    ("demo-shaker", "Pro Shaker 700 ml", "pure-core", ["accessories"],
     "Leak-proof shaker with mixing ball and storage.", "images/supplements/shaker.svg",
     "شيكر shaker", {},
     [("Black", "700 ml", None, "150", None, 40), ("Orange", "700 ml", None, "150", None, 22)]),
]


class Command(BaseCommand):
    help = "Create supplement categories (and optionally demo products)."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Also create sample brands and products.")

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for order, (slug, name, icon, description) in enumerate(CATEGORIES):
            _, was_created = Category.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "icon": icon, "description": description, "display_order": order},
            )
            created += was_created
        self.stdout.write(self.style.SUCCESS(f"Categories ready ({created} new, {len(CATEGORIES)} total)."))

        if not options["demo"]:
            return

        brands = {}
        for slug, name in BRANDS:
            brands[slug], _ = Brand.objects.get_or_create(slug=slug, defaults={"name": name})

        for order, (slug, name, brand, cats, short, image, keywords, flags, variants) in enumerate(DEMO):
            product, _ = SupplementProduct.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "brand": brands[brand],
                    "short_description": short,
                    "description": short + "\n\nSample product created by seed_supplements --demo. Replace it with a real one.",
                    "how_to_use": "Mix one serving with water or milk as directed on the label.",
                    "image": image,
                    "search_keywords": keywords,
                    "is_best_seller": flags.get("best", False),
                    "is_featured": flags.get("featured", False),
                    "display_order": order,
                    "is_active": True,
                },
            )
            product.categories.set(Category.objects.filter(slug__in=cats))
            for position, (flavor, size, servings, price, compare, stock) in enumerate(variants):
                SupplementVariant.objects.update_or_create(
                    product=product, flavor=flavor, size_label=size,
                    defaults={
                        "servings": servings,
                        "price": Decimal(price),
                        "price_sar": Decimal(int(Decimal(price) * Decimal("0.078"))),   # sample SAR price
                        "compare_at_price": Decimal(compare) if compare else None,
                        "compare_at_price_sar": (
                            Decimal(int(Decimal(compare) * Decimal("0.078"))) if compare else None
                        ),
                        "stock": stock,
                        "display_order": position,
                        "is_active": True,
                    },
                )
        self.stdout.write(self.style.SUCCESS(f"Demo catalogue ready ({len(DEMO)} products)."))
