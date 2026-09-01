
# permissions/middleware.py

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse

from .utils import check_url_permission


# permissions/middleware.py

import re
from django.shortcuts import redirect, reverse
from django.contrib import messages
from django.conf import settings


class PermissionMiddleware:
    """
    Middleware for checking URL-level permissions.

    Rules:
    - Superusers bypass permission checks.
    - Unauthenticated users are not checked here.
    - Exempt URLs bypass permission checks.
    - Users without view permission are redirected
      to the no-permission page.
    - AutoLogoutMiddleware এর সাথে সামঞ্জস্যপূর্ণ।
    """

    EXEMPT_PREFIXES = (
        "/admin/",
        "/login/",
        "/account/login/",
        "/account/logout/",
        "/static/",
        "/media/",
        # ✅ AutoLogout এর জন্য
        "/account/ping-session/",
    )

    # ✅ Regex exempt patterns (ঐচ্ছিক)
    EXEMPT_PATTERNS = (
        r'^/account/login/$',
        r'^/account/logout/$',
        r'^/account/register/$',
    )

    def __init__(self, get_response):
        self.get_response = get_response

        # Resolve once when middleware is initialized.
        try:
            self.no_permission_url = reverse("permissions:no_permission")
        except:
            self.no_permission_url = "/permissions/no-permission/"

    def __call__(self, request):
        current_path = request.path

        # ============================================================
        # 1. CHECK: No Permission Page
        # ============================================================
        if current_path == self.no_permission_url:
            response = self.get_response(request)
            return response

        # ============================================================
        # 2. CHECK: Exempt URLs (Prefix)
        # ============================================================
        if current_path.startswith(self.EXEMPT_PREFIXES):
            response = self.get_response(request)
            return response

        # ============================================================
        # 3. CHECK: Exempt URLs (Regex)
        # ============================================================
        for pattern in self.EXEMPT_PATTERNS:
            if re.match(pattern, current_path):
                response = self.get_response(request)
                return response

        # ============================================================
        # 4. CHECK: Unauthenticated Users
        # ============================================================
        if not request.user.is_authenticated:
            response = self.get_response(request)
            return response

        # ============================================================
        # 5. CHECK: Superusers
        # ============================================================
        if request.user.is_superuser:
            response = self.get_response(request)
            return response

        # ============================================================
        # 6. CHECK: User Profile Exists
        # ============================================================
        if not hasattr(request.user, 'profile'):
            messages.warning(request, "Your profile is incomplete. Please update your profile.")
            response = self.get_response(request)
            return response

        # ============================================================
        # 7. CHECK: User has Permission
        # ============================================================
        from .utils import check_url_permission  # আপনার utility function

        has_permission = check_url_permission(
            request.user,
            current_path,
            "view",
        )

        if not has_permission:
            messages.error(request, "আপনার এই পেজ দেখার অনুমতি নেই!")
            return redirect(self.no_permission_url)

        # ============================================================
        # 8. PERMISSION GRANTED
        # ============================================================
        response = self.get_response(request)
        return response