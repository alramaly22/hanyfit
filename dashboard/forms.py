"""Form building for the generic dashboard editor.

* ``ImageSourceWidget`` -- one control for a picture field: preview, an
  "upload" button (JavaScript shrinks the photo in the browser first, because
  Vercel rejects request bodies over ~4.5 MB) and a plain URL box. It still
  works with JavaScript off: a normal file input is posted with the form and
  handled in ``DashboardModelForm.clean``.
* slug fields are optional: leave blank and one is made from the name.
"""

import uuid

from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet, inlineformset_factory, modelform_factory
from django.utils.text import slugify

from .media import store_upload


class ImageSourceWidget(forms.TextInput):
    template_name = "dashboard/widgets/image_source.html"

    def __init__(self, attrs=None):
        super().__init__(attrs={"placeholder": "https://... or upload a picture", **(attrs or {})})

    def get_context(self, name, value, attrs):
        ctx = super().get_context(name, value, attrs)
        ctx["widget"]["upload_name"] = f"{name}__upload"
        ctx["widget"]["preview"] = _preview_url(value)
        return ctx

    def value_from_datadict(self, data, files, name):
        return data.get(name)


def _preview_url(value):
    from store.models import resolve_image

    return resolve_image(value or "")


def _unique_slug(model, base, exclude_pk=None):
    base = slugify(base) or f"item-{uuid.uuid4().hex[:6]}"
    base = base[:80]
    slug, n = base, 2
    qs = model.objects.all()
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


class DashboardModelForm(forms.ModelForm):
    """Base class: handles image uploads and blank slugs."""

    image_field_names = ()
    slug_source = "name"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A picture can arrive as a URL *or* as an upload, so the field itself
        # is never "required"; clean() enforces it once it knows which.
        self._required_images = set()
        for name in self.image_field_names:
            if name in self.fields:
                if self.fields[name].required:
                    self._required_images.add(name)
                self.fields[name].required = False
                self.fields[name].widget = ImageSourceWidget()
        # The owner enters BOTH prices; the SAR one is optional in the database
        # only so older rows keep working.
        if "price_sar" in self.fields:
            self.fields["price_sar"].required = True
        if "slug" in self.fields:
            self.fields["slug"].required = False
            self.fields["slug"].help_text = "Leave empty to create it from the name."

    def clean(self):
        cleaned = super().clean()
        for name in self.image_field_names:
            upload = self.files.get(f"{self.add_prefix(name)}__upload")
            if upload:
                try:
                    cleaned[name] = store_upload(upload, upload.name).url
                except ValidationError as exc:
                    self.add_error(name, exc)
            if name in self._required_images and not cleaned.get(name) and name not in self.errors:
                self.add_error(name, "Please upload a picture or paste its address.")
        if cleaned.get("compare_at_price") and not cleaned.get("compare_at_price_sar") and "compare_at_price_sar" in self.fields:
            self.add_error("compare_at_price_sar", "Add the old price in SAR too (or clear the EGP one).")
        if cleaned.get("compare_at_price_sar") and not cleaned.get("compare_at_price") and "compare_at_price" in self.fields:
            self.add_error("compare_at_price", "Add the old price in EGP too (or clear the SAR one).")
        if "slug" in self.fields and not cleaned.get("slug"):
            source = cleaned.get(self.slug_source) or ""
            cleaned["slug"] = _unique_slug(self._meta.model, source, self.instance.pk)
        return cleaned

    def _post_clean(self):
        # ModelForm validates the model instance after clean(); make sure the
        # generated slug/upload URL reached it first.
        for name in self.image_field_names + ("slug",):
            if name in self.cleaned_data:
                setattr(self.instance, name, self.cleaned_data[name])
        super()._post_clean()


def build_form(resource, instance=None, data=None, files=None):
    fields = [f for _, names, *_ in resource.fieldsets for f in names]
    form_class = modelform_factory(
        resource.model,
        form=DashboardModelForm,
        fields=fields,
    )
    form_class.image_field_names = tuple(resource.image_fields)
    form_class.slug_source = resource.help_slug_from
    # Slug is optional even though the model field is required.
    return form_class(data=data, files=files, instance=instance, prefix="f")


def _row_form_class(inline):
    """Inline row form that ignores untouched new rows.

    A new row is "blank" when its key number (stock for sizes, price for
    flavours) is empty, or a 0 stock on a size row: pre-filled size rows the
    owner did not use must not be saved as sold-out sizes or raise "required".
    """
    keys = tuple(inline.skip_if_blank)

    class RowForm(forms.ModelForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Alert level is optional: leaving it empty keeps the current (or default) value.
            if "low_stock_threshold" in self.fields:
                self.fields["low_stock_threshold"].required = False
            if "price_sar" in self.fields:
                self.fields["price_sar"].required = True

        def clean_low_stock_threshold(self):
            value = self.cleaned_data.get("low_stock_threshold")
            if value is None:
                field = self._meta.model._meta.get_field("low_stock_threshold")
                return self.instance.low_stock_threshold if self.instance.pk else field.get_default()
            return value

        def has_changed(self):
            if self.instance.pk is None and keys:
                for key in keys:
                    posted = (self.data.get(self.add_prefix(key)) or "").strip()
                    if posted in ("", "0") if key == "stock" else posted == "":
                        return False
            return super().has_changed()

    return RowForm


def _formset_class(inline):
    """Formset that insists on at least one real row when the inline asks for it."""
    message = inline.required_msg

    class RowsFormSet(BaseInlineFormSet):
        def clean(self):
            super().clean()
            if not message or any(self.errors):
                return
            kept = [
                f for f in self.forms
                if getattr(f, "cleaned_data", None) and not f.cleaned_data.get("DELETE")
            ]
            if not kept:
                raise ValidationError(message)

    return RowsFormSet


def build_formsets(resource, instance=None, data=None, files=None):
    sets = []
    for index, inline in enumerate(resource.inlines):
        extra = inline.extra
        initial = None
        if inline.initial:
            initial = inline.initial(instance)
            extra = len(initial)
        FormSet = inlineformset_factory(
            resource.model,
            inline.model,
            fk_name=inline.fk_name,
            form=_row_form_class(inline),
            formset=_formset_class(inline),
            fields=inline.fields,
            extra=extra,
            can_delete=True,
        )
        formset = FormSet(
            data=data,
            files=files,
            instance=instance,
            prefix=f"inl{index}",
            initial=initial,
        )
        sets.append((inline, formset))
    return sets
