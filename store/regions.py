"""Delivery regions per country.

Egypt  -> the 27 governorates.
Saudi  -> the 13 administrative regions (manatiq).

Each entry is (value stored on the order, label shown to the customer).
The stored value is always the English name so dashboard reports stay
consistent; the label is bilingual so Arabic readers recognise it.
"""

EGYPT_GOVERNORATES = [
    ("Cairo", "القاهرة"), ("Giza", "الجيزة"), ("Alexandria", "الإسكندرية"),
    ("Qalyubia", "القليوبية"), ("Port Said", "بورسعيد"), ("Suez", "السويس"),
    ("Dakahlia", "الدقهلية"), ("Sharqia", "الشرقية"), ("Gharbia", "الغربية"),
    ("Monufia", "المنوفية"), ("Beheira", "البحيرة"), ("Kafr El Sheikh", "كفر الشيخ"),
    ("Damietta", "دمياط"), ("Ismailia", "الإسماعيلية"), ("North Sinai", "شمال سيناء"),
    ("South Sinai", "جنوب سيناء"), ("Fayoum", "الفيوم"), ("Beni Suef", "بني سويف"),
    ("Minya", "المنيا"), ("Assiut", "أسيوط"), ("Sohag", "سوهاج"), ("Qena", "قنا"),
    ("Luxor", "الأقصر"), ("Aswan", "أسوان"), ("Red Sea", "البحر الأحمر"),
    ("New Valley", "الوادي الجديد"), ("Matrouh", "مطروح"),
]

SAUDI_REGIONS = [
    ("Riyadh", "الرياض"), ("Makkah", "مكة المكرمة"), ("Madinah", "المدينة المنورة"),
    ("Qassim", "القصيم"), ("Eastern Province", "المنطقة الشرقية"), ("Asir", "عسير"),
    ("Tabuk", "تبوك"), ("Hail", "حائل"), ("Northern Borders", "الحدود الشمالية"),
    ("Jazan", "جازان"), ("Najran", "نجران"), ("Al Bahah", "الباحة"), ("Al Jouf", "الجوف"),
]

REGIONS = {"EG": EGYPT_GOVERNORATES, "SA": SAUDI_REGIONS}

PLACEHOLDERS = {
    "EG": "Select your governorate / اختر المحافظة",
    "SA": "Select your region / اختر المنطقة",
}
LABELS = {"EG": "Governorate", "SA": "Region"}


def choices_for(country):
    """(value, label) pairs for a <select>, including the empty first option."""
    rows = REGIONS.get(country, [])
    return [("", PLACEHOLDERS.get(country, "Select"))] + [(en, f"{en} — {ar}") for en, ar in rows]


def valid_values(country):
    return {en for en, _ in REGIONS.get(country, [])}
