# permissions/utils.py

import re
from django.contrib.auth.models import Group
from django.db import transaction
from django.urls import URLPattern, URLResolver, get_resolver
from django.conf import settings

from .models import URLPermission


# ============================================================
# CONSTANTS
# ============================================================

PERMISSION_ACTIONS = {
    "view": "can_view",
    "create": "can_create",
    "edit": "can_edit",
    "delete": "can_delete",
    "add": "can_create",      # ✅ Alias for create
    "update": "can_edit",     # ✅ Alias for edit
    "remove": "can_delete",   # ✅ Alias for delete
}

EXEMPT_URL_PREFIXES = (
    "/permissions/no-permission/",
    "/login/",
    "/account/login/",        # ✅ যোগ করা
    "/logout/",
    "/account/logout/",       # ✅ যোগ করা
    "/admin/",
    "/static/",
    "/media/",
    "/account/ping-session/", # ✅ AutoLogout এর জন্য
)

FULL_ACCESS_PERMISSIONS = {
    "can_view": True,
    "can_create": True,
    "can_edit": True,
    "can_delete": True,
}

NO_ACCESS_PERMISSIONS = {
    "can_view": False,
    "can_create": False,
    "can_edit": False,
    "can_delete": False,
}

# ✅ Regex exempt patterns
EXEMPT_URL_PATTERNS = (
    r'^/account/login/$',
    r'^/account/logout/$',
    r'^/account/register/$',
)


# ============================================================
# URL NORMALIZATION
# ============================================================

def normalize_url_path(url_path):
    """
    Normalize URL path.
    
    Examples:
        dashboard/       -> /dashboard/
        /dashboard/      -> /dashboard/
        /dashboard       -> /dashboard/
    """
    if not url_path:
        return "/"
    
    url_path = str(url_path).strip()
    
    if not url_path.startswith("/"):
        url_path = f"/{url_path}"
    
    if not url_path.endswith("/"):
        url_path = f"{url_path}/"
    
    return url_path


# ============================================================
# EXEMPT URL CHECK
# ============================================================

def is_exempt_url(url_path):
    """
    Return True if URL does not require permission checking.
    """
    url_path = normalize_url_path(url_path)
    
    # ✅ Check prefix exemptions
    if url_path.startswith(EXEMPT_URL_PREFIXES):
        return True
    
    # ✅ Check regex exemptions
    for pattern in EXEMPT_URL_PATTERNS:
        if re.match(pattern, url_path):
            return True
    
    return False


# ============================================================
# CHECK URL PERMISSION
# ============================================================

def check_url_permission(user, url_path, action="view"):
    """
    Check whether a user has permission to access a URL.
    
    Supported actions:
        view, create, add, edit, update, delete, remove
    """
    # Authentication
    if not user or not user.is_authenticated:
        return False
    
    # Superuser
    if user.is_superuser:
        return True
    
    # Exempt URLs
    if is_exempt_url(url_path):
        return True
    
    # Normalize action
    action = str(action).lower().strip()
    permission_field = PERMISSION_ACTIONS.get(action, "can_view")
    
    # Get permissions
    permissions = get_user_permissions_for_url(user=user, url_path=url_path)
    
    return permissions.get(permission_field, False)


# ============================================================
# GET ALL PROJECT URLS
# ============================================================

def get_all_urls():
    """
    Collect all URL patterns from the Django URL resolver.
    
    Returns:
        list[dict]
    """
    url_patterns = []
    resolver = get_resolver()
    
    def extract_urls(patterns, prefix=""):
        for pattern in patterns:
            # Normal URLPattern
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
    
    # ✅ Remove duplicates (keep first occurrence)
    seen = set()
    unique_patterns = []
    for item in url_patterns:
        if item["url_path"] not in seen:
            seen.add(item["url_path"])
            unique_patterns.append(item)
    
    return unique_patterns


# ============================================================
# GENERATE SAFE URL NAME
# ============================================================

def generate_url_name(url_path):
    """
    Generate a fallback URL name when a URL pattern
    does not have a named URL.
    """
    name = url_path.replace("/", "_").replace("-", "_").strip("_")
    return name or "root"


# ============================================================
# MAKE UNIQUE URL NAME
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
# SYNC URL PERMISSIONS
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
    
    # ✅ Remove duplicate URL paths
    unique_urls = {}
    for url_data in all_urls:
        url_path = normalize_url_path(url_data["url_path"])
        if url_path not in unique_urls:
            unique_urls[url_path] = {**url_data, "url_path": url_path}
    
    all_urls = list(unique_urls.values())
    
    # Existing database records
    existing_permissions = list(URLPermission.objects.all())
    permissions_by_path = {p.url_path: p for p in existing_permissions}
    existing_names = {p.url_name: p.url_path for p in existing_permissions if p.url_name}
    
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
            
            # ✅ Update URL name if missing
            if not permission.url_name:
                new_name = make_unique_url_name(base_name, url_path, existing_names)
                permission.url_name = new_name
                changed = True
            
            # ✅ Reactivate if inactive
            if not permission.is_active:
                permission.is_active = True
                changed = True
            
            if changed:
                permissions_to_update.append(permission)
                updated_count += 1
            continue
        
        # ✅ New URL
        url_name = make_unique_url_name(base_name, url_path, existing_names)
        new_permissions.append(URLPermission(
            url_name=url_name,
            url_path=url_path,
            description=f"Permission for {url_path}",
            is_active=True,
        ))
    
    # ✅ Deactivate removed URLs
    for permission in existing_permissions:
        if permission.url_path not in current_paths and permission.is_active:
            permission.is_active = False
            permissions_to_update.append(permission)
            deactivated_count += 1
    
    # ✅ Bulk create
    if new_permissions:
        URLPermission.objects.bulk_create(new_permissions, batch_size=500)
        created_count = len(new_permissions)
    
    # ✅ Bulk update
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
# GET USER PERMISSIONS FOR URL
# ============================================================

def get_user_permissions_for_url(user, url_path):
    """
    Return all permissions for a user against a URL.
    
    Returns:
        {
            "can_view": True/False,
            "can_create": True/False,
            "can_edit": True/False,
            "can_delete": True/False,
        }
    """
    # Authentication
    if not user or not user.is_authenticated:
        return NO_ACCESS_PERMISSIONS.copy()
    
    # Superuser
    if user.is_superuser:
        return FULL_ACCESS_PERMISSIONS.copy()
    
    # Normalize URL
    url_path = normalize_url_path(url_path)
    
    # Exempt URL
    if is_exempt_url(url_path):
        return FULL_ACCESS_PERMISSIONS.copy()
    
    # ✅ User profile check
    if not hasattr(user, 'profile'):
        return NO_ACCESS_PERMISSIONS.copy()
    
    # Find URL permission
    try:
        url_permission = URLPermission.objects.only("id").get(
            url_path=url_path,
            is_active=True,
        )
    except URLPermission.DoesNotExist:
        return NO_ACCESS_PERMISSIONS.copy()
    
    # User groups
    group_ids = list(user.groups.values_list("id", flat=True))
    if not group_ids:
        return NO_ACCESS_PERMISSIONS.copy()
    
    # ✅ Check permissions using exists()
    return {
        "can_view": url_permission.can_view_groups.filter(id__in=group_ids).exists(),
        "can_create": url_permission.can_create_groups.filter(id__in=group_ids).exists(),
        "can_edit": url_permission.can_edit_groups.filter(id__in=group_ids).exists(),
        "can_delete": url_permission.can_delete_groups.filter(id__in=group_ids).exists(),
    }


# ============================================================
# GET USER PERMISSION MAP
# ============================================================

def get_user_permission_map(user, url_paths=None):
    """
    Efficiently calculate permissions for multiple URLs.
    
    This is the preferred function for:
        - middleware
        - dashboards
        - menus
        - URL permission lists
    """
    # Authentication
    if not user or not user.is_authenticated:
        return {}
    
    # Superuser
    if user.is_superuser:
        if url_paths is None:
            permissions = URLPermission.objects.filter(is_active=True)
            return {p.url_path: FULL_ACCESS_PERMISSIONS.copy() for p in permissions}
        return {normalize_url_path(path): FULL_ACCESS_PERMISSIONS.copy() for path in url_paths}
    
    # ✅ User profile check
    if not hasattr(user, 'profile'):
        return {}
    
    # User groups
    group_ids = list(user.groups.values_list("id", flat=True))
    if not group_ids:
        return {}
    
    # URL queryset
    queryset = URLPermission.objects.filter(is_active=True)
    
    if url_paths is not None:
        normalized_paths = [normalize_url_path(path) for path in url_paths]
        queryset = queryset.filter(url_path__in=normalized_paths)
    
    # Prefetch permission groups
    queryset = queryset.prefetch_related(
        "can_view_groups",
        "can_create_groups",
        "can_edit_groups",
        "can_delete_groups",
    )
    
    # Build permission map
    permission_map = {}
    group_ids_set = set(group_ids)
    
    for permission in queryset:
        view_ids = set(permission.can_view_groups.values_list("id", flat=True))
        create_ids = set(permission.can_create_groups.values_list("id", flat=True))
        edit_ids = set(permission.can_edit_groups.values_list("id", flat=True))
        delete_ids = set(permission.can_delete_groups.values_list("id", flat=True))
        
        permission_map[permission.url_path] = {
            "can_view": bool(group_ids_set & view_ids),
            "can_create": bool(group_ids_set & create_ids),
            "can_edit": bool(group_ids_set & edit_ids),
            "can_delete": bool(group_ids_set & delete_ids),
        }
    
    return permission_map


# ============================================================
# CHECK MULTIPLE URL PERMISSIONS
# ============================================================

def check_user_permissions(user, url_paths):
    """
    Return permission map for multiple URLs.
    
    Example:
        permissions = check_user_permissions(
            request.user,
            ["/dashboard/", "/account/users/", "/invoice/"],
        )
    """
    return get_user_permission_map(user=user, url_paths=url_paths)


# ============================================================
# ✅ NEW: GET PERMISSION BY URL NAME
# ============================================================

def get_permission_by_url_name(url_name):
    """
    Get URLPermission object by URL name.
    """
    try:
        return URLPermission.objects.get(url_name=url_name, is_active=True)
    except URLPermission.DoesNotExist:
        return None


# ============================================================
# ✅ NEW: GET USER PERMISSION FOR URL NAME
# ============================================================

def check_user_permission_by_name(user, url_name, action="view"):
    """
    Check if user has permission for a URL by its name.
    """
    permission = get_permission_by_url_name(url_name)
    if not permission:
        return False
    
    return check_url_permission(user, permission.url_path, action)


# ============================================================
# ✅ NEW: GET ALL PERMISSIONS FOR USER
# ============================================================

def get_all_user_permissions(user):
    """
    Get all permissions for a user across all URLs.
    """
    if not user or not user.is_authenticated:
        return {}
    
    if user.is_superuser:
        permissions = URLPermission.objects.filter(is_active=True)
        return {p.url_path: FULL_ACCESS_PERMISSIONS.copy() for p in permissions}
    
    if not hasattr(user, 'profile'):
        return {}
    
    group_ids = list(user.groups.values_list("id", flat=True))
    if not group_ids:
        return {}
    
    queryset = URLPermission.objects.filter(is_active=True).prefetch_related(
        "can_view_groups", "can_create_groups", "can_edit_groups", "can_delete_groups"
    )
    
    permission_map = {}
    group_ids_set = set(group_ids)
    
    for permission in queryset:
        view_ids = set(permission.can_view_groups.values_list("id", flat=True))
        create_ids = set(permission.can_create_groups.values_list("id", flat=True))
        edit_ids = set(permission.can_edit_groups.values_list("id", flat=True))
        delete_ids = set(permission.can_delete_groups.values_list("id", flat=True))
        
        permission_map[permission.url_path] = {
            "can_view": bool(group_ids_set & view_ids),
            "can_create": bool(group_ids_set & create_ids),
            "can_edit": bool(group_ids_set & edit_ids),
            "can_delete": bool(group_ids_set & delete_ids),
        }
    
    return permission_map