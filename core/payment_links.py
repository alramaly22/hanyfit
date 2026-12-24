"""Product + currency -> payment link registry (Online Coaching, Books).

Single source of truth for every coaching-package and book payment link.
Before this file existed, the EGP links lived hardcoded inline in the
accounts templates (pricing.html / index.html / book.html) and the SAR
links lived in accounts/international_links.py, with a template-level
``{% if is_egypt %}`` choosing between the two. Every value below is
copied unchanged from one of those two places -- nothing here is a new or
invented link.

Online Coaching and Books have no Order/Payment model of their own yet
(see the country/currency audit): a "payment link" is a hosted Fawaterk
checkout page created manually in the Fawaterk dashboard, or a WhatsApp
fallback while a link for a given (product, currency) combination has not
been created yet. Nothing here charges anything itself.

KNOWN GAPS -- see missing_combinations() below. Every SAR entry was already
blank before this refactor (Fawaterk links for the Saudi packages/books had
not been created yet); they are carried over as blank rather than invented,
so the WhatsApp fallback keeps covering them exactly as it did before.
"""

from django.conf import settings

# ---------------------------------------------------------------------------
# Online Coaching -- 1 / 2 / 3 month packages.
# EGP links copied from accounts/templates/accounts/pricing.html (and the
# identical ones in index.html). SAR links copied from the previous
# accounts/international_links.py:COACHING_SAR_LINKS.
# ---------------------------------------------------------------------------
COACHING_LINKS = {
    # SAR prices are now 299 / 549 / 799. The old hosted links charge the old
    # amounts (199 / 299 / 399), so "SAR" is left empty (button opens WhatsApp)
    # until new Fawaterk links are pasted here. Old links:
    #   month_1: https://app.fawaterk.com/paymentRequest/show/40529
    #   month_2: https://app.fawaterk.com/pg/body-upgrade
    #   month_3: https://app.fawaterk.com/pg/body-upgrade
    "month_1": {  # 1 Month -- 1,499 EGP / 299 SAR
        "EGP": "https://app.fawaterk.com/pg/ashtrak-shhr1",
        # Body Transformation, 1 month (SAR).
        "SAR": "",
    },
    "month_2": {  # 2 Months -- 2,799 EGP / 549 SAR
        "EGP": "https://app.fawaterk.com/pg/ashtrk-shhryn-2",
        # Body Transformation, 2 months (SAR).
        "SAR": "",
    },
    "month_3": {  # 3 Months -- 3,999 EGP / 799 SAR  ("تدريب 3 شهور")
        "EGP": "https://app.fawaterk.com/pg/shhr1",
        # Body Transformation, 3 months (SAR).
        "SAR": "",
    },
    # ADVANCED / steroid package ("استرويد") -- priced and linked per currency
    # exactly like the three packages above (shown on the 4th pricing card).
    "advanced_month_1": {  # شهر استرويد -- 3,000 EGP / 500 SAR
        "EGP": "https://app.fawaterk.com/pg/ghany",
        "SAR": "https://app.fawaterk.com/pg/hany-e",
    },
    "advanced_month_3": {  # 3 شهور استرويد -- 6,000 EGP / 1,200 SAR
        "EGP": "https://app.fawaterk.com/pg/hany-m",
        "SAR": "https://app.fawaterk.com/pg/astroyd",
    },
}

# Other Fawaterk links supplied earlier, kept for reference only (not rendered):
#   3 شهور تغيير الجسم     (3 months)  https://app.fawaterk.com/pg/body-upgrade
#   VIP Personal Training  (3 months)  https://app.fawaterk.com/pg/personal-coaching

# ---------------------------------------------------------------------------
# Books -- each has one Arabic link + one English link per currency.
# EGP links copied from accounts/templates/accounts/book.html. SAR links
# copied from the previous accounts/international_links.py:BOOKS_SAR_LINKS.
# ---------------------------------------------------------------------------
BOOK_LINKS = {
    "recipe_mastery": {  # Recipe Mastery Book -- 149 EGP / 50 SAR
        "EGP": {
            "ar": "https://app.fawaterk.com/pg/ktab-osfat",
            "en": "https://app.fawaterk.com/pg/healthy-recipes-book",
        },
        "SAR": {"ar": "", "en": ""},
    },
    "supplements_guide": {  # Ultimate Supplements Guide -- 149 EGP / 50 SAR
        "EGP": {
            "ar": "https://app.fawaterk.com/pg/ktab-mkmlat",
            "en": "https://app.fawaterk.com/pg/supplements-1",
        },
        "SAR": {"ar": "", "en": ""},
    },
    "exercise_guide": {  # Exercise Training Guide -- 149 EGP / 50 SAR
        "EGP": {
            "ar": "https://app.fawaterk.com/pg/ktab-tmryn0",
            "en": "https://app.fawaterk.com/pg/workout-guide",
        },
        "SAR": {"ar": "", "en": ""},
    },
    "substances_risks": {  # Substances: Risks & Consequences -- 149 EGP / 50 SAR
        "EGP": {
            "ar": "https://app.fawaterk.com/pg/ktab-almoad-almhsn1",
            "en": "https://app.fawaterk.com/pg/performance-enhancing-substances-book1",
        },
        "SAR": {"ar": "", "en": ""},
    },
}


# ---------------------------------------------------------------------------
# Calculators -- Protein Replacement Calculator / Calories Replacement
# Calculator (sold from the index page "Tools" section). One Fawaterk
# link per currency (no language split -- both calculators are now a
# single bilingual page, see accounts/templates/accounts/protein.html and
# calories.html). 199 EGP / 35 SAR for both.
# ---------------------------------------------------------------------------
CALCULATOR_LINKS = {
    "protein": {  # Protein Replacement Calculator -- 199 EGP / 35 SAR
        "EGP": "https://app.fawaterk.com/paymentRequest/show/40698",
        "SAR": "https://app.fawaterk.com/paymentRequest/show/40697",
    },
    "calories": {  # Calories Replacement Calculator -- 199 EGP / 35 SAR
        "EGP": "https://app.fawaterk.com/paymentRequest/show/40699",
        "SAR": "https://app.fawaterk.com/paymentRequest/show/40696",
    },
}


def _whatsapp_fallback():
    """Shown instead of a blank link, so a button never dead-ends.

    Built from settings.STORE_WHATSAPP_NUMBER rather than a second
    hardcoded phone number, so there is one place that number is
    maintained.
    """
    return f"https://wa.me/{settings.STORE_WHATSAPP_NUMBER}"


def whatsapp_link():
    """Coach Hany's WhatsApp chat link (the existing STORE_WHATSAPP_NUMBER)."""
    return _whatsapp_fallback()


def coaching_link(product_key, currency_code):
    """The payment link for a coaching package, in the given currency."""
    return (COACHING_LINKS.get(product_key) or {}).get(currency_code) or _whatsapp_fallback()


def book_link(product_key, currency_code, lang):
    """The payment link for a book, in the given currency and language."""
    by_currency = BOOK_LINKS.get(product_key) or {}
    return (by_currency.get(currency_code) or {}).get(lang) or _whatsapp_fallback()


def calculator_link(product_key, currency_code):
    """The payment link for a calculator (Protein/Calories), in this currency."""
    return (CALCULATOR_LINKS.get(product_key) or {}).get(currency_code) or _whatsapp_fallback()


def missing_combinations():
    """(kind, product_key, currency_code[, lang]) tuples with no link yet.

    Nothing here is fixed automatically -- this only reports the gap so it
    can be filled with a real link before it matters. See core/tests.py,
    which surfaces the current list without failing the build over it.
    """
    missing = []
    for key, by_currency in COACHING_LINKS.items():
        for currency_code, link in by_currency.items():
            if not link:
                missing.append(("coaching", key, currency_code))
    for key, by_currency in BOOK_LINKS.items():
        for currency_code, by_lang in by_currency.items():
            for lang, link in by_lang.items():
                if not link:
                    missing.append(("book", key, currency_code, lang))
    for key, by_currency in CALCULATOR_LINKS.items():
        for currency_code, link in by_currency.items():
            if not link:
                missing.append(("calculator", key, currency_code))
    return missing
