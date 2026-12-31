from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from .context import shell
from .models import Access, Branch
from .views import branch_for


class BranchSelectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.active = Branch.objects.create(name="Assigned location", code="assigned")
        cls.other = Branch.objects.create(name="Other location", code="other")
        cls.inactive = Branch.objects.create(name="Inactive", code="inactive", active=False)
        cls.staff = User.objects.create_user("branch-staff")
        cls.unassigned = User.objects.create_user("unassigned-staff")
        cls.admin = User.objects.create_superuser("branch-owner", password="test-long-password")
        access, _ = Access.objects.get_or_create(user=cls.staff)
        access.branches.set([cls.active, cls.inactive])

    def request(self, user, branch_id):
        return SimpleNamespace(user=user, session={"branch": branch_id})

    def test_selected_branch_avoids_shell_counts_and_company(self):
        request = self.request(self.staff, self.active.pk)
        with self.assertNumQueries(4):
            expected = shell(request)["current_branch"]
        with self.assertNumQueries(1):
            result = branch_for(request)
        self.assertEqual(result, expected)
        self.assertEqual(result, self.active)

    def test_unavailable_selection_falls_back_to_assigned_active_branch(self):
        for selected in (self.other.pk, self.inactive.pk, None, 999999):
            with self.subTest(selected=selected):
                request = self.request(self.staff, selected)
                expected = shell(request)["current_branch"]
                with self.assertNumQueries(2):
                    result = branch_for(request)
                self.assertEqual(result, expected)
                self.assertEqual(result, self.active)

    def test_superuser_keeps_access_to_all_active_locations(self):
        request = self.request(self.admin, self.other.pk)
        expected = shell(request)["current_branch"]
        with self.assertNumQueries(1):
            result = branch_for(request)
        self.assertEqual(result, expected)
        self.assertEqual(result, self.other)

    def test_no_assigned_active_branch_still_denies(self):
        request = self.request(self.unassigned, self.other.pk)
        self.assertIsNone(shell(request)["current_branch"])
        with self.assertNumQueries(2), self.assertRaises(PermissionDenied):
            branch_for(request)

    def test_anonymous_request_still_denies_without_queries(self):
        request = self.request(AnonymousUser(), self.active.pk)
        self.assertIsNone(shell(request)["current_branch"])
        with self.assertNumQueries(0), self.assertRaises(PermissionDenied):
            branch_for(request)
