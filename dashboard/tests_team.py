from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse

from store.tests import TEST_SETTINGS

from .models import DashboardAccess

User = get_user_model()


@override_settings(**TEST_SETTINGS)
class TeamAccessTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser("boss", "b@x.com", "pw12345678")

    def make_member(self, sections):
        user = User.objects.create_user("emp", password="pw12345678")
        user.user_permissions.add(Permission.objects.get(codename="access_dashboard"))
        access = DashboardAccess(user=user)
        access.set_allowed(sections)
        access.save()
        return user

    def test_owner_creates_limited_user(self):
        self.client.force_login(self.owner)
        r = self.client.post(reverse("dash_team_new"), {
            "username": "sara", "password": "Str0ng-pass-99", "email": "", "is_active": "on",
            "sections": ["orders", "stock"],
        })
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["form"].errors)
        u = User.objects.get(username="sara")
        self.assertFalse(u.is_superuser)
        self.assertEqual(u.dashboard_access.allowed(), {"orders", "stock"})
        self.assertTrue(u.has_perm("store.access_dashboard"))

    def test_member_only_reaches_ticked_sections(self):
        self.client.force_login(self.make_member(["orders"]))
        self.assertEqual(self.client.get(reverse("dashboard_orders")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dash_list", args=["products"])).status_code, 403)
        self.assertEqual(self.client.get(reverse("dash_list", args=["supplements"])).status_code, 403)
        self.assertEqual(self.client.get(reverse("dash_stock")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dash_media")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dash_list", args=["meals"])).status_code, 403)

    def test_overview_redirects_to_first_allowed_page(self):
        self.client.force_login(self.make_member(["stock"]))
        r = self.client.get(reverse("dashboard_overview"))
        self.assertRedirects(r, reverse("dash_stock"), fetch_redirect_response=False)

    def test_member_cannot_open_team_pages_or_make_users(self):
        self.client.force_login(self.make_member(["orders", "apparel", "supplements", "meals", "stock", "media", "overview"]))
        self.assertEqual(self.client.get(reverse("dash_team")).status_code, 403)
        r = self.client.post(reverse("dash_team_new"), {"username": "x", "password": "Str0ng-pass-99", "sections": ["orders"]})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(User.objects.filter(username="x").exists())

    def test_nav_hides_unticked_sections(self):
        self.client.force_login(self.make_member(["orders"]))
        html = self.client.get(reverse("dashboard_orders")).content.decode()
        self.assertNotIn(reverse("dash_stock"), html)
        self.assertNotIn(reverse("dash_team"), html)

    def test_owner_sees_team_link_and_all_sections(self):
        self.client.force_login(self.owner)
        html = self.client.get(reverse("dashboard_overview")).content.decode()
        self.assertIn(reverse("dash_team"), html)
        self.assertEqual(self.client.get(reverse("dash_list", args=["products"])).status_code, 200)

    def test_user_without_access_row_keeps_full_access(self):
        user = User.objects.create_user("legacy", password="pw12345678")
        user.user_permissions.add(Permission.objects.get(codename="access_dashboard"))
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("dash_list", args=["products"])).status_code, 200)
        self.assertEqual(self.client.get(reverse("dash_team")).status_code, 403)

    def test_needs_at_least_one_section_and_weak_password_rejected(self):
        self.client.force_login(self.owner)
        r = self.client.post(reverse("dash_team_new"), {"username": "z", "password": "12345678"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="z").exists())

    def test_edit_and_disable_and_delete(self):
        member = self.make_member(["orders"])
        self.client.force_login(self.owner)
        r = self.client.post(reverse("dash_team_edit", args=[member.pk]), {"sections": ["stock", "media"], "password": ""})
        self.assertEqual(r.status_code, 302)
        member.refresh_from_db()
        self.assertFalse(member.is_active)  # unchecked box disables
        self.assertEqual(member.dashboard_access.allowed(), {"stock", "media"})
        self.client.post(reverse("dash_team_delete", args=[member.pk]))
        self.assertFalse(User.objects.filter(pk=member.pk).exists())
