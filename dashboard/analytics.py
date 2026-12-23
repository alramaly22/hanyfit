"""Numbers behind the dashboard's analytics section.

Periods are calendar days in the site's time zone and include today.
A "visitor" is one browser (see store/middleware.py), not one page view.
"""
from datetime import datetime, time, timedelta

from django.db.models import Count, DecimalField, F, Sum
from django.db.models.functions import TruncDay, TruncHour, TruncMonth
from django.utils import timezone

from store.models import Order, OrderItem, PageVisit

RANGES = [("today", "Today"), ("week", "7 days"), ("month", "30 days"), ("year", "12 months")]


def _midnight(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def _months_back(day, n):
    y, m = divmod(day.year * 12 + day.month - 1 - n, 12)
    return day.replace(year=y, month=m + 1, day=1)


def _window(key, today):
    """(start, previous_start, bucket_starts)."""
    if key == "today":
        start = _midnight(today)
        return start, _midnight(today - timedelta(1)), [start + timedelta(hours=h) for h in range(timezone.localtime().hour + 1)]
    if key == "year":
        months = [_months_back(today, n) for n in range(11, -1, -1)]
        return _midnight(months[0]), _midnight(_months_back(today, 23)), [_midnight(d) for d in months]
    days = 7 if key == "week" else 30
    first = today - timedelta(days - 1)
    return _midnight(first), _midnight(first - timedelta(days)), [_midnight(first + timedelta(i)) for i in range(days)]


def _visitors(qs):
    return qs.aggregate(v=Count("session_key", distinct=True), p=Count("id"))


def _change(now, before):
    return None if not before else round((now - before) * 100 / before)


def build(key):
    if key not in dict(RANGES):
        key = "month"
    today = timezone.localdate()
    now = timezone.now()
    start, prev_start, buckets = _window(key, today)
    # Compare with the same elapsed share of the previous period.
    prev_end = min(prev_start + (now - start), start)

    periods = []
    for k, label in RANGES:
        s = _window(k, today)[0]
        periods.append({"label": label, **_visitors(PageVisit.objects.filter(created_at__gte=s))})

    cur = _visitors(PageVisit.objects.filter(created_at__gte=start))
    old = _visitors(PageVisit.objects.filter(created_at__gte=prev_start, created_at__lt=prev_end))

    paid = Order.objects.filter(payment_status=Order.PaymentStatus.PAID)
    in_range = paid.filter(paid_at__gte=start)
    before = paid.filter(paid_at__gte=prev_start, paid_at__lt=prev_end)
    items = OrderItem.objects.filter(order__in=in_range)
    orders_now, orders_old = in_range.count(), before.count()
    units_now = items.aggregate(n=Sum("quantity"))["n"] or 0
    units_old = OrderItem.objects.filter(order__in=before).aggregate(n=Sum("quantity"))["n"] or 0

    revenue = list(in_range.values("currency").annotate(total=Sum("total_price")).order_by("currency"))
    products = list(
        items.values("product_name", "item_type", "order__currency")
        .annotate(units=Sum("quantity"),
                  total=Sum(F("unit_price") * F("quantity"), output_field=DecimalField()))
        .order_by("-units", "product_name")[:25]
    )
    shops = {"apparel": "Sportswear", "supplement": "Supplements", "meal": "HanyFit Meals"}
    for row in products:
        row["shop"] = shops.get(row["item_type"], row["item_type"])

    trunc = {"today": TruncHour, "year": TruncMonth}.get(key, TruncDay)
    visits = {r["b"]: r for r in PageVisit.objects.filter(created_at__gte=start)
              .annotate(b=trunc("created_at")).values("b")
              .annotate(v=Count("session_key", distinct=True), p=Count("id"))}
    sales = list(in_range.annotate(b=trunc("paid_at")).values("b", "currency")
                 .annotate(total=Sum("total_price"), n=Count("id")))
    money = {(r["b"], r["currency"]): float(r["total"]) for r in sales}
    counts = {}
    for r in sales:
        counts[r["b"]] = counts.get(r["b"], 0) + r["n"]

    return {
        "key": key,
        "ranges": RANGES,
        "periods": periods,
        "cards": [
            {"label": "Visitors", "icon": "ri-group-line", "value": cur["v"], "change": _change(cur["v"], old["v"])},
            {"label": "Page views", "icon": "ri-eye-line", "value": cur["p"], "change": _change(cur["p"], old["p"])},
            {"label": "Paid orders", "icon": "ri-shopping-bag-3-line", "value": orders_now, "change": _change(orders_now, orders_old)},
            {"label": "Units sold", "icon": "ri-box-3-line", "value": units_now, "change": _change(units_now, units_old)},
        ],
        "revenue": revenue,
        "products": products,
        "chart": {
            "unit": {"today": "hour", "year": "month"}.get(key, "day"),
            "labels": [b.isoformat() for b in buckets],
            "visitors": [visits.get(b, {}).get("v", 0) for b in buckets],
            "views": [visits.get(b, {}).get("p", 0) for b in buckets],
            "orders": [counts.get(b, 0) for b in buckets],
            "egp": [money.get((b, "EGP"), 0) for b in buckets],
            "sar": [money.get((b, "SAR"), 0) for b in buckets],
        },
    }
