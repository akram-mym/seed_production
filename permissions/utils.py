# permissions/utils.py

import re
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.urls import URLPattern, URLResolver, get_resolver
from django.utils import timezone

from .models import URLPermission


PERMISSION_ACTIONS = {
    "view": "can_view",
    "create": "can_create",
    "edit": "can_edit",
    "delete": "can_delete",
    "add": "can_create",
    "update": "can_edit",
    "remove": "can_delete",
}

EXEMPT_URL_PREFIXES = (
    "/permissions/no-permission/",
    "/login/",
    "/account/login/",
    "/logout/",
    "/account/logout/",
    "/admin/",
    "/static/",
    "/media/",
    "/account/ping-session/",
)

EXEMPT_URL_PATTERNS = (
    r'^/account/login/$',
    r'^/account/logout/$',
    r'^/account/register/$',
)

FULL_ACCESS_PERMISSIONS = {
    "can_view": True, "can_create": True,
    "can_edit": True, "can_delete": True,
}

NO_ACCESS_PERMISSIONS = {
    "can_view": False, "can_create": False,
    "can_edit": False, "can_delete": False,
}


def normalize_url_path(url_path):
    if not url_path:
        return "/"
    url_path = str(url_path).strip()
    if not url_path.startswith("/"):
        url_path = f"/{url_path}"
    if not url_path.endswith("/"):
        url_path = f"{url_path}/"
    return url_path


def is_exempt_url(url_path):
    url_path = normalize_url_path(url_path)
    if url_path.startswith(EXEMPT_URL_PREFIXES):
        return True
    for pattern in EXEMPT_URL_PATTERNS:
        if re.match(pattern, url_path):
            return True
    return False


def _user_has_profile(user):
    """Safe profile check without repeated queries."""
    try:
        _ = user.profile
        return True
    except ObjectDoesNotExist:
        return False
    except AttributeError:
        return False


def _extract_group_ids(permission, group_ids_set):
    """Extract permission flags from prefetched M2M."""
    return {
        "can_view": bool(group_ids_set & {g.id for g in permission.can_view_groups.all()}),
        "can_create": bool(group_ids_set & {g.id for g in permission.can_create_groups.all()}),
        "can_edit": bool(group_ids_set & {g.id for g in permission.can_edit_groups.all()}),
        "can_delete": bool(group_ids_set & {g.id for g in permission.can_delete_groups.all()}),
    }


def check_url_permission(user, url_path, action="view"):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if is_exempt_url(url_path):
        return True

    action = str(action).lower().strip()
    permission_field = PERMISSION_ACTIONS.get(action, "can_view")
    permissions = get_user_permissions_for_url(user=user, url_path=url_path)
    return permissions.get(permission_field, False)


def get_user_permissions_for_url(user, url_path):
    if not user or not user.is_authenticated:
        return NO_ACCESS_PERMISSIONS.copy()
    if user.is_superuser:
        return FULL_ACCESS_PERMISSIONS.copy()

    url_path = normalize_url_path(url_path)
    if is_exempt_url(url_path):
        return FULL_ACCESS_PERMISSIONS.copy()

    if not _user_has_profile(user):
        return NO_ACCESS_PERMISSIONS.copy()

    url_permission = URLPermission.objects.filter(
        url_path=url_path, is_active=True,
    ).prefetch_related(
        "can_view_groups", "can_create_groups",
        "can_edit_groups", "can_delete_groups",
    ).first()

    if not url_permission:
        return NO_ACCESS_PERMISSIONS.copy()

    group_ids_set = set(user.groups.values_list("id", flat=True))
    if not group_ids_set:
        return NO_ACCESS_PERMISSIONS.copy()

    return _extract_group_ids(url_permission, group_ids_set)


def get_user_permission_map(user, url_paths=None):
    if not user or not user.is_authenticated:
        return {}
    if user.is_superuser:
        if url_paths is None:
            return {
                p.url_path: FULL_ACCESS_PERMISSIONS.copy()
                for p in URLPermission.objects.filter(is_active=True)
            }
        return {
            normalize_url_path(p): FULL_ACCESS_PERMISSIONS.copy()
            for p in url_paths
        }

    if not _user_has_profile(user):
        return {}

    group_ids_set = set(user.groups.values_list("id", flat=True))
    if not group_ids_set:
        return {}

    queryset = URLPermission.objects.filter(is_active=True)
    if url_paths is not None:
        normalized = [normalize_url_path(p) for p in url_paths]
        queryset = queryset.filter(url_path__in=normalized)

    queryset = queryset.prefetch_related(
        "can_view_groups", "can_create_groups",
        "can_edit_groups", "can_delete_groups",
    )

    return {
        p.url_path: _extract_group_ids(p, group_ids_set)
        for p in queryset
    }


def get_all_user_permissions(user):
    """Wrapper — avoid duplicate logic."""
    return get_user_permission_map(user, url_paths=None)

# ============================================================
# GET ALL PROJECT URLS  ← NEW
# ============================================================

def get_all_urls():
    """
    Collect all URL patterns from the Django URL resolver.
    Returns a list of dicts with url_path, url_name, view_name.
    """
    url_patterns = []
    resolver = get_resolver()

    def extract_urls(patterns, prefix=""):
        for pattern in patterns:
            # URLPattern
            if isinstance(pattern, URLPattern):
                url_path = normalize_url_path(prefix + str(pattern.pattern))
                url_name = pattern.name or ""
                callback = getattr(pattern, "callback", None)
                view_name = ""

                if callback:
                    module = getattr(callback, "__module__", "")
                    name = getattr(callback, "__name__", "")
                    if module and name:
                        view_name = f"{module}.{name}"

                url_patterns.append({
                    "url_path": url_path,
                    "url_name": url_name,
                    "view_name": view_name,
                })

            # Include / URLResolver
            elif isinstance(pattern, URLResolver):
                new_prefix = prefix + str(pattern.pattern)
                extract_urls(pattern.url_patterns, new_prefix)

    extract_urls(resolver.url_patterns)

    # Remove duplicates (keep first occurrence)
    seen = set()
    unique_patterns = []
    for item in url_patterns:
        if item["url_path"] not in seen:
            seen.add(item["url_path"])
            unique_patterns.append(item)

    return unique_patterns


# ============================================================
# GENERATE SAFE URL NAME  ← NEW
# ============================================================

def generate_url_name(url_path):
    """
    Generate a fallback URL name when a URL pattern
    does not have a named URL.
    """
    name = re.sub(r'[^a-zA-Z0-9]+', '_', url_path).strip('_')
    return name or "root"


# ============================================================
# MAKE UNIQUE URL NAME  ← NEW
# ============================================================

def make_unique_url_name(base_name, url_path, existing_names):
    """
    Generate a unique URLPermission.url_name.
    """
    if not base_name:
        base_name = generate_url_name(url_path)

    candidate = base_name
    counter = 1

    while candidate in existing_names and existing_names[candidate] != url_path:
        candidate = f"{base_name}_{counter}"
        counter += 1

    existing_names[candidate] = url_path
    return candidate


# ============================================================
# SYNC URL PERMISSIONS  ← এটাই views.py import করছে
# ============================================================

@transaction.atomic
def sync_url_permissions():
    """
    Synchronize Django URL patterns with URLPermission.

    Optimizations:
        - One database read for existing permissions
        - No database queries inside the main loop
        - bulk_create() for new permissions
        - bulk_update() for changed permissions
        - transaction.atomic() for consistency
    """
    all_urls = get_all_urls()

    # Remove duplicate URL paths
    unique_urls = {}
    for url_data in all_urls:
        url_path = normalize_url_path(url_data["url_path"])
        if url_path not in unique_urls:
            unique_urls[url_path] = {**url_data, "url_path": url_path}

    all_urls = list(unique_urls.values())

    # Existing database records
    existing_permissions = list(URLPermission.objects.all())
    permissions_by_path = {p.url_path: p for p in existing_permissions}
    existing_names = {
        p.url_name: p.url_path
        for p in existing_permissions
        if p.url_name
    }

    # Tracking
    new_permissions = []
    permissions_to_update = []
    current_paths = set()

    created_count = 0
    updated_count = 0
    deactivated_count = 0

    # Process current URLs
    for url_data in all_urls:
        url_path = normalize_url_path(url_data["url_path"])
        current_paths.add(url_path)

        base_name = url_data["url_name"] or generate_url_name(url_path)
        permission = permissions_by_path.get(url_path)

        if permission:
            changed = False

            # Update URL name if missing
            if not permission.url_name:
                new_name = make_unique_url_name(
                    base_name, url_path, existing_names
                )
                permission.url_name = new_name
                changed = True

            # Reactivate if inactive
            if not permission.is_active:
                permission.is_active = True
                changed = True

            if changed:
                permission.updated_at = timezone.now()  # ✅ auto_now fix
                permissions_to_update.append(permission)
                updated_count += 1
            continue

        # New URL
        url_name = make_unique_url_name(base_name, url_path, existing_names)
        new_permissions.append(URLPermission(
            url_name=url_name,
            url_path=url_path,
            description=f"Permission for {url_path}",
            is_active=True,
        ))

    # Deactivate removed URLs
    for permission in existing_permissions:
        if permission.url_path not in current_paths and permission.is_active:
            permission.is_active = False
            permission.updated_at = timezone.now()
            permissions_to_update.append(permission)
            deactivated_count += 1

    # Bulk create
    if new_permissions:
        URLPermission.objects.bulk_create(new_permissions, batch_size=500)
        created_count = len(new_permissions)

    # Bulk update
    if permissions_to_update:
        URLPermission.objects.bulk_update(
            permissions_to_update,
            fields=["url_name", "is_active", "updated_at"],
            batch_size=500,
        )

    return {
        "created": created_count,
        "updated": updated_count,
        "deactivated": deactivated_count,
        "total": len(all_urls),
    }


# ============================================================
# CHECK MULTIPLE URL PERMISSIONS  ← NEW
# ============================================================

def check_user_permissions(user, url_paths):
    """Return permission map for multiple URLs."""
    return get_user_permission_map(user=user, url_paths=url_paths)


# ============================================================
# GET PERMISSION BY URL NAME  ← NEW
# ============================================================

def get_permission_by_url_name(url_name):
    """Get URLPermission object by URL name."""
    try:
        return URLPermission.objects.get(url_name=url_name, is_active=True)
    except URLPermission.DoesNotExist:
        return None


# ============================================================
# CHECK USER PERMISSION BY NAME  ← NEW
# ============================================================

def check_user_permission_by_name(user, url_name, action="view"):
    """Check if user has permission for a URL by its name."""
    permission = get_permission_by_url_name(url_name)
    if not permission:
        return False
    return check_url_permission(user, permission.url_path, action)