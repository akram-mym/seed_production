from django.test import TestCase

# Create your tests here.
# tests/test_integration.py
from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from permissions.models import URLPermission

class PermissionIntegrationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user("u", password="p")
        self.group = Group.objects.create(name="g")
        self.user.groups.add(self.group)
        self.perm = URLPermission.objects.create(
            url_name="dashboard", url_path="/dashboard/",
        )
        self.perm.can_view_groups.add(self.group)

    def test_middleware_blocks_anonymous(self):
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.url)

    def test_middleware_allows_authorized(self):
        self.client.force_login(self.user)
        response = self.client.get("/dashboard/")
        self.assertNotEqual(response.status_code, 302)

    def test_admin_loads(self):
        response = self.client.get("/admin/permissions/urlpermission/")
        self.assertIn(response.status_code, (200, 302))