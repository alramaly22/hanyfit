from django import template

register = template.Library()


@register.filter
def call(func, arg):
    """``{{ column.thumb|call:obj }}``: apply a registry callable to a row."""
    try:
        return func(arg) if callable(func) else func
    except Exception:  # a broken thumbnail must never break the whole list page
        return ""
