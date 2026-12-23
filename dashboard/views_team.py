"""Owner-only: create dashboard users and choose what each one may open."""

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from store.dashboard import dashboard_required

from .models import DashboardAccess

User = get_user_model()


class TeamForm(forms.Form):
    username = forms.CharField(max_length=150, label="Username")
    email = forms.EmailField(required=False, label="Email (optional)")
    password = forms.CharField(widget=forms.PasswordInput(render_value=False), required=False, label="Password")
    is_active = forms.BooleanField(required=False, initial=True, label="Account is active")
    sections = forms.MultipleChoiceField(
        choices=DashboardAccess.SECTIONS, required=False, widget=forms.CheckboxSelectMultiple, label="Can open"
    )

    def __init__(self, *args, instance=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance = instance
        if instance is not None:
            self.fields["username"].disabled = True
            self.fields["password"].label = "New password (leave empty to keep the old one)"
        else:
            self.fields["password"].required = True

    def clean_username(self):
        name = self.cleaned_data["username"].strip()
        if self.instance is None and User.objects.filter(username__iexact=name).exists():
            raise forms.ValidationError("This username is already taken.")
        return name

    def clean_password(self):
        pw = self.cleaned_data.get("password")
        if pw:
            validate_password(pw)
        return pw

    def clean(self):
        data = super().clean()
        if not data.get("sections"):
            self.add_error("sections", "Tick at least one section, or the user will see nothing.")
        return data


def _owner_only(request):
    if not request.user.is_superuser:
        raise PermissionDenied("Only the owner can manage the team.")


def _team_qs():
    return User.objects.filter(dashboard_access__isnull=False, is_superuser=False).select_related("dashboard_access")


@dashboard_required
def team_list(request):
    _owner_only(request)
    rows = [{"user": u, "sections": [dict(DashboardAccess.SECTIONS)[s] for s in u.dashboard_access.allowed()]} for u in _team_qs()]
    return render(request, "dashboard/team_list.html", {"rows": rows, "active": "team"})


@dashboard_required
def team_edit(request, pk=None):
    _owner_only(request)
    user = get_object_or_404(_team_qs(), pk=pk) if pk else None
    initial = {}
    if user:
        initial = {"username": user.username, "email": user.email, "is_active": user.is_active,
                   "sections": list(user.dashboard_access.allowed())}
    form = TeamForm(request.POST or None, instance=user, initial=initial)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        with transaction.atomic():
            if user is None:
                user = User.objects.create_user(username=d["username"], email=d["email"], password=d["password"])
                user.user_permissions.add(Permission.objects.get(codename="access_dashboard"))
                access = DashboardAccess(user=user)
            else:
                user.email = d["email"]
                user.is_active = d["is_active"]
                if d["password"]:
                    user.set_password(d["password"])
                user.save()
                access = user.dashboard_access
            access.set_allowed(d["sections"])
            access.save()
        messages.success(request, "Saved.")
        return redirect("dash_team")
    return render(request, "dashboard/team_form.html", {"form": form, "member": user, "active": "team"})


@dashboard_required
@require_POST
def team_delete(request, pk):
    _owner_only(request)
    user = get_object_or_404(_team_qs(), pk=pk)
    user.delete()
    messages.success(request, "User removed.")
    return redirect("dash_team")
