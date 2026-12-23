"""Generic dashboard editor: list, create, edit, delete and quick-edit for every
resource declared in ``registry.py``.

Every view is wrapped in ``dashboard_required`` (login + the
``store.access_dashboard`` permission) and re-fetches objects by (resource,
pk) from the database, so nothing the browser sends is trusted: the resource
key must exist in the registry, the pk must belong to that model, and the
field names accepted by the toggle / quick-edit endpoints are whitelisted by
the column definitions.
"""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import format_html
from django.views.decorators.http import require_http_methods, require_POST

from store.dashboard import dashboard_required

from .forms import build_form, build_formsets
from .registry import BY_KEY, GROUPS, RESOURCES
from .stock import stock_alerts, stock_alert_counts

PAGE_SIZE = 25


def _resource(key):
    try:
        return BY_KEY[key]
    except KeyError:
        raise Http404("Unknown section")


def _sortable(resource):
    return {c.sort for c in resource.columns if c.sort}


def _apply_search(qs, resource, text):
    text = (text or "").strip()
    if not text or not resource.search:
        return qs
    cond = Q()
    for term in text.split()[:5]:
        term_q = Q()
        for fieldname in resource.search:
            term_q |= Q(**{f"{fieldname}__icontains": term})
        cond &= term_q
    return qs.filter(cond).distinct()


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------

@dashboard_required
def resource_list(request, key):
    resource = _resource(key)
    qs = resource.get_queryset()

    q = request.GET.get("q", "")
    qs = _apply_search(qs, resource, q)

    active_filters = {}
    for flt in resource.filters:
        value = request.GET.get(flt.param, "")
        options = flt.options()
        valid = {str(v) for v, _ in options}
        if value and value in valid:
            qs = flt.apply(qs, value).distinct()
            active_filters[flt.param] = value

    sort = request.GET.get("sort", "")
    if sort.lstrip("-") in _sortable(resource):
        qs = qs.order_by(sort, "pk")
    else:
        sort = ""
        qs = qs.order_by(*resource.ordering)

    summary = resource.summary(resource.get_queryset()) if resource.summary else []

    paginator = Paginator(qs, PAGE_SIZE)
    page = paginator.get_page(request.GET.get("page"))

    qs_no_page = request.GET.copy()
    qs_no_page.pop("page", None)

    rows = []
    for obj in page.object_list:
        cells = []
        for col in resource.columns:
            cells.append({"col": col, "value": col.get(obj)})
        rows.append({"obj": obj, "cells": cells, "edit_url": resource.edit_url(obj),
                     "public": resource.public_url(obj) if resource.public_url else ""})

    return render(
        request,
        "dashboard/resource_list.html",
        {
            "resource": resource,
            "rows": rows,
            "page": page,
            "q": q,
            "filters": [(f, f.options(), active_filters.get(f.param, "")) for f in resource.filters],
            "sort": sort,
            "sortable": _sortable(resource),
            "keep_qs": qs_no_page.urlencode(),
            "has_filters": bool(q or active_filters),
            "summary": summary,
            "active": f"res:{resource.key}",
            "page_title": resource.plural,
            "group_label": dict((g, l) for g, l, _ in GROUPS).get(resource.group, ""),
            "can_bulk": resource.bulk_active and resource.has_field("is_active"),
        },
    )


# ---------------------------------------------------------------------------
# Create / edit
# ---------------------------------------------------------------------------

def _save_form(request, resource, instance):
    """Validate the main form and its inline rows together; save all or nothing.

    Returns ``(obj, form, formsets, saved)``. The inline rows are validated
    against the (possibly still unsaved) parent, then attached to it after the
    parent has been written, inside one transaction.
    """
    posted = request.method == "POST"
    form = build_form(resource, instance, request.POST if posted else None, request.FILES if posted else None)
    parent = instance if instance is not None else form.instance
    formsets = build_formsets(resource, parent, request.POST if posted else None, request.FILES if posted else None)

    if not posted:
        return None, form, formsets, False

    form_ok = form.is_valid()
    sets_ok = all(fs.is_valid() for _, fs in formsets)
    if not (form_ok and sets_ok):
        return None, form, formsets, False

    try:
        with transaction.atomic():
            obj = form.save()
            for _, fs in formsets:
                fs.instance = obj
                fs.save()
    except IntegrityError:
        form.add_error(None, "Two rows are identical (same size or same flavour and size). Remove the duplicate.")
        return None, form, formsets, False
    return obj, form, formsets, True


@dashboard_required
@require_http_methods(["GET", "POST"])
def resource_new(request, key):
    resource = _resource(key)
    if not resource.allow_create:
        raise Http404()
    obj, form, formsets, saved = _save_form(request, resource, None)
    if saved:
        messages.success(request, format_html("Created {} “{}”.", resource.singular, resource.label_of(obj)))
        return _after_save(request, resource, obj)
    if request.method == "POST":
        messages.error(request, "Some fields need attention. They are marked below.")
    return _render_form(request, resource, None, form, formsets)


@dashboard_required
@require_http_methods(["GET", "POST"])
def resource_edit(request, key, pk):
    resource = _resource(key)
    instance = get_object_or_404(resource.get_queryset(), pk=pk)
    obj, form, formsets, saved = _save_form(request, resource, instance)
    if saved:
        messages.success(request, format_html("Saved {} “{}”.", resource.singular, resource.label_of(obj)))
        return _after_save(request, resource, obj)
    if request.method == "POST":
        messages.error(request, "Some fields need attention. They are marked below.")
    return _render_form(request, resource, instance, form, formsets)


def _after_save(request, resource, obj):
    action = request.POST.get("_after", "list")
    if action == "continue":
        return redirect(resource.edit_url(obj))
    if action == "another" and resource.allow_create:
        return redirect(resource.new_url())
    return redirect(resource.list_url())


def _render_form(request, resource, instance, form, formsets):
    sections = []
    for title, names, *rest in resource.fieldsets:
        sections.append(
            {
                "title": title,
                "help": rest[0] if rest else "",
                "fields": [form[n] for n in names if n in form.fields],
            }
        )
    return render(
        request,
        "dashboard/resource_form.html",
        {
            "resource": resource,
            "form": form,
            "sections": sections,
            "formsets": formsets,
            "instance": instance,
            "public": resource.public_url(instance) if (instance and resource.public_url) else "",
            "active": f"res:{resource.key}",
            "page_title": (f"Edit {resource.singular}" if instance else f"New {resource.singular}"),
            "group_label": dict((g, l) for g, l, _ in GROUPS).get(resource.group, ""),
        },
    )


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

@dashboard_required
@require_http_methods(["GET", "POST"])
def resource_delete(request, key, pk):
    resource = _resource(key)
    if not resource.allow_delete:
        raise Http404()
    obj = get_object_or_404(resource.get_queryset(), pk=pk)
    if request.method == "POST":
        label = resource.label_of(obj)
        try:
            obj.delete()
        except ProtectedError:
            messages.error(
                request,
                f"“{label}” is used by other records, so it can't be deleted. Hide it instead.",
            )
            return redirect(resource.edit_url(obj))
        messages.success(request, f"Deleted {resource.singular} “{label}”.")
        return redirect(resource.list_url())
    return render(
        request,
        "dashboard/resource_delete.html",
        {
            "resource": resource, "obj": obj, "label": resource.label_of(obj),
            "has_hide": resource.has_field("is_active"),
            "active": f"res:{resource.key}", "page_title": f"Delete {resource.singular}",
        },
    )


# ---------------------------------------------------------------------------
# Quick actions (all POST, all whitelisted by the registry)
# ---------------------------------------------------------------------------

def _column_for(resource, name, kind):
    for col in resource.columns:
        if col.name == name and col.kind == kind and (col.toggle if kind == "bool" else col.quick_edit):
            return col
    raise Http404()


@dashboard_required
@require_POST
def resource_toggle(request, key, pk, field):
    resource = _resource(key)
    _column_for(resource, field, "bool")
    obj = get_object_or_404(resource.model, pk=pk)
    new_value = not getattr(obj, field)
    resource.model.objects.filter(pk=obj.pk).update(**{field: new_value})
    return JsonResponse({"ok": True, "value": new_value})


@dashboard_required
@require_POST
def resource_set(request, key, pk, field):
    resource = _resource(key)
    _column_for(resource, field, "number")
    obj = get_object_or_404(resource.model, pk=pk)
    try:
        value = int(request.POST.get("value", ""))
    except ValueError:
        return JsonResponse({"ok": False, "error": "Enter a whole number."}, status=400)
    if value < 0 or value > 1_000_000:
        return JsonResponse({"ok": False, "error": "Out of range."}, status=400)
    resource.model.objects.filter(pk=obj.pk).update(**{field: value})
    return JsonResponse({"ok": True, "value": value})


@dashboard_required
@require_POST
def resource_bulk(request, key):
    resource = _resource(key)
    ids = [int(i) for i in request.POST.getlist("ids") if i.isdigit()][:500]
    action = request.POST.get("action")
    qs = resource.model.objects.filter(pk__in=ids)
    if not ids:
        messages.error(request, "Select at least one row first.")
    elif action in ("show", "hide") and resource.has_field("is_active"):
        n = qs.update(is_active=(action == "show"))
        messages.success(request, f"{'Showing' if action == 'show' else 'Hid'} {n} {resource.plural.lower()}.")
    elif action == "delete" and resource.allow_delete:
        try:
            n = qs.count()
            qs.delete()
            messages.success(request, f"Deleted {n} {resource.plural.lower()}.")
        except ProtectedError:
            messages.error(request, "Some of those are in use and can't be deleted. Hide them instead.")
    else:
        messages.error(request, "Unknown action.")
    target = request.POST.get("next") or ""
    if not target.startswith("/") or target.startswith("//"):
        target = resource.list_url()
    return redirect(target)


# ---------------------------------------------------------------------------
# Media library
# ---------------------------------------------------------------------------

def _used_image_urls():
    """Every picture address currently saved on a product, category, brand or meal."""
    used = set()
    for resource in RESOURCES:
        for name in resource.image_fields:
            used.update(v for v in resource.model.objects.values_list(name, flat=True) if v)
    return used


@dashboard_required
@require_http_methods(["GET", "POST"])
def media_library(request):
    from .models import MediaAsset

    if request.method == "POST":
        asset = get_object_or_404(MediaAsset, pk=request.POST.get("delete") or 0)
        if asset.url in _used_image_urls():
            messages.error(request, "That picture is still used by a product, so it was kept.")
        else:
            asset.delete()
            messages.success(request, "Picture deleted.")
        return redirect("dash_media")

    used = _used_image_urls()
    page = Paginator(MediaAsset.objects.only("sha256", "width", "height", "size", "original_name", "content_type", "created_at"), 36).get_page(request.GET.get("page"))
    items = [{"asset": a, "url": a.url, "used": a.url in used} for a in page.object_list]
    return render(
        request,
        "dashboard/media_library.html",
        {"items": items, "page": page, "active": "media", "page_title": "Media library"},
    )


# ---------------------------------------------------------------------------
# Stock alerts
# ---------------------------------------------------------------------------

@dashboard_required
def stock_page(request):
    alerts = stock_alerts()
    kind = request.GET.get("show")
    if kind in ("out", "low"):
        alerts = [a for a in alerts if a["kind"] == kind]
    return render(request, "dashboard/stock_alerts.html", {
        "alerts": alerts,
        "counts": stock_alert_counts(),
        "show": kind or "",
        "active": "stock",
        "page_title": "Stock alerts",
    })


@dashboard_required
@require_POST
def stock_restock(request, kind, pk):
    """Set the quantity (and optionally the alert level) of one size/flavour."""
    from store.models import ProductVariant
    from supplements.models import SupplementVariant

    model = {"apparel": ProductVariant, "supp": SupplementVariant}.get(kind)
    if model is None:
        raise Http404()
    variant = get_object_or_404(model.objects.select_related("product"), pk=pk)

    def whole(name):
        raw = (request.POST.get(name) or "").strip()
        return int(raw) if raw.isdigit() and int(raw) <= 1_000_000 else None

    stock, threshold = whole("stock"), whole("low_stock_threshold")
    if stock is None:
        messages.error(request, "Type the quantity you now have, as a whole number.")
    else:
        variant.stock = stock
        fields = ["stock"]
        if threshold is not None:
            variant.low_stock_threshold = threshold
            fields.append("low_stock_threshold")
        variant.save(update_fields=fields)
        name = str(variant)
        messages.success(request, format_html("Updated stock for “{}”: {} in stock.", name, stock))
    nxt = request.POST.get("next") or ""
    return redirect(nxt if nxt.startswith("/dashboard/") else "dash_stock")
