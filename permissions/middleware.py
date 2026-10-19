
# permissions/middleware.py

import re

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import redirect, resolve_url
from django.urls import NoReverseMatch, reverse

from .utils import check_url_permission


class PermissionMiddleware:
    """
    URL-level permission middleware.
    """

    EXEMPT_PREFIXES = (
        "/admin/",
        "/static/",
        "/media/",
        "/login/",
        "/logout/",
        "/register/",
        "/password-reset/",
        "/no-permission/",
    )

    EXEMPT_PATTERNS = (
        r"^/api/public/.*$",
        r"^/health/?$",
    )

    ACTION_MAP = {
        "GET": "view",
        "HEAD": "view",
        "OPTIONS": "view",
        "POST": "create",
        "PUT": "edit",
        "PATCH": "edit",
        "DELETE": "delete",
    }

    def __init__(self, get_response):
        self.get_response = get_response
        self.exempt_prefixes = tuple(
            getattr(settings, "PERMISSION_EXEMPT_PREFIXES", self.EXEMPT_PREFIXES)
        )
        self.exempt_patterns = tuple(
            re.compile(p) for p in self.EXEMPT_PATTERNS
        )
        self.login_url = getattr(settings, "LOGIN_URL", "/account/login/")
        self._no_permission_url = None

    @property
    def no_permission_url(self):
        if self._no_permission_url is None:
            try:
                self._no_permission_url = reverse("permissions:no_permission")
            except NoReverseMatch:
                self._no_permission_url = "/no-permission/"
        return self._no_permission_url

    def __call__(self, request):
        # 1️⃣ Exempt URL
        if self._is_exempt(request.path):
            return self.get_response(request)

        user = request.user

        # 2️⃣ Superuser
        if user.is_authenticated and user.is_superuser:
            return self.get_response(request)

        # 3️⃣ Unauthenticated → login
        if not user.is_authenticated:
            return redirect_to_login(
                request.get_full_path(),
                resolve_url(self.login_url),
            )

        # 4️⃣ Profile check
        try:
            profile = user.profile
        except (ObjectDoesNotExist, AttributeError):
            profile = None

        if profile is None:
            messages.error(
                request,
                "আপনার অ্যাকাউন্টে কোনো প্রোফাইল নেই। অ্যাডমিনের সাথে যোগাযোগ করুন।",
            )
            return redirect(self.no_permission_url)

        # 5️⃣ URL permission (method-aware)
        action = self.ACTION_MAP.get(request.method, "view")
        if not check_url_permission(user, request.path, action=action):
            messages.warning(request, "এই পেজে আপনার প্রবেশাধিকার নেই।")
            return redirect(self.no_permission_url)

        return self.get_response(request)

    def _is_exempt(self, path: str) -> bool:
        if path.startswith(self.exempt_prefixes):
            return True
        return any(p.match(path) for p in self.exempt_patterns)