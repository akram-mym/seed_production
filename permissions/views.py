# permissions/views.py

import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group, Permission, User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import GroupForm, RoleGroupForm
from .models import RoleGroup, URLPermission
from .utils import sync_url_permissions


# ============================================================
# CONSTANTS
# ============================================================

PERMISSION_ACTIONS = {
    "view": "can_view_groups",
    "edit": "can_edit_groups",
    "delete": "can_delete_groups",
    "create": "can_create_groups",
}

DEFAULT_GROUPS = {"Admin", "Staff", "Viewer"}
SYSTEM_GROUPS = {"Admin", "Superuser"}


# ============================================================
# HELPERS
# ============================================================

def is_superuser_or_admin(user):
    """
    Allow only:
    - Superuser
    - User belonging to Admin group
    """
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or user.groups.filter(name="Admin").exists()
        )
    )


def get_permission_field(action):
    """
    Convert action name into URLPermission M2M field name.
    """
    return PERMISSION_ACTIONS.get(action)


def get_permission_ids(url_permission):
    """
    Return permission group IDs for all actions.
    """
    return {
        "can_view": list(
            url_permission.can_view_groups.values_list(
                "id",
                flat=True,
            )
        ),
        "can_edit": list(
            url_permission.can_edit_groups.values_list(
                "id",
                flat=True,
            )
        ),
        "can_delete": list(
            url_permission.can_delete_groups.values_list(
                "id",
                flat=True,
            )
        ),
        "can_create": list(
            url_permission.can_create_groups.values_list(
                "id",
                flat=True,
            )
        ),
    }


def build_permission_data(queryset):
    """
    Convert URLPermission queryset into template-friendly data.
    """
    permissions = []

    for permission in queryset:
        group_ids = get_permission_ids(permission)

        permissions.append({
            "id": permission.id,
            "url_name": permission.url_name,
            "url_path": permission.url_path,
            "description": permission.description,
            "view_name": getattr(permission, "view_name", ""),
            "is_active": permission.is_active,
            **group_ids,
        })

    return permissions


def get_access_level(
    view_count,
    edit_count,
    delete_count,
    create_count,
):
    """
    Determine group access level.
    """
    total = (
        view_count
        + edit_count
        + delete_count
        + create_count
    )

    if total == 0:
        return "no_permission"

    if (
        view_count > 0
        and edit_count == 0
        and delete_count == 0
        and create_count == 0
    ):
        return "view_only"

    if (
        view_count > 0
        and edit_count > 0
        and delete_count > 0
        and create_count > 0
    ):
        return "full"

    return "partial"


# ============================================================
# GROUP CRUD
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def group_list(request):
    """
    Display all Django groups.
    """
    groups = (
        Group.objects
        .annotate(permission_count=Count("permissions"))
        .order_by("name")
    )

    search_query = request.GET.get("search", "").strip()

    if search_query:
        groups = groups.filter(
            name__icontains=search_query
        )

    paginator = Paginator(groups, 12)
    page_obj = paginator.get_page(
        request.GET.get("page", 1)
    )

    context = {
        "groups": page_obj,
        "total_groups": Group.objects.count(),
        "search_query": search_query,
        "page_obj": page_obj,
        "is_paginated": page_obj.has_other_pages(),
    }

    return render(
        request,
        "permissions/group_list.html",
        context,
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def group_create(request):
    """
    Create a Django group.
    """
    if request.method == "POST":
        form = GroupForm(request.POST)

        if form.is_valid():
            group = form.save()

            messages.success(
                request,
                f'Group "{group.name}" created successfully.',
            )

            return redirect(
                "permissions:group_list"
            )
    else:
        form = GroupForm()

    return render(
        request,
        "permissions/group/group_form.html",
        {
            "form": form,
            "title": "Create Group",
        },
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def group_update(request, pk):
    """
    Update a Django group.
    """
    group = get_object_or_404(
        Group,
        pk=pk,
    )

    if request.method == "POST":
        form = GroupForm(
            request.POST,
            instance=group,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                f'Group "{group.name}" updated successfully.',
            )

            return redirect(
                "permissions:group_list"
            )
    else:
        form = GroupForm(
            instance=group
        )

    return render(
        request,
        "permissions/group/group_form.html",
        {
            "form": form,
            "title": "Update Group",
            "group": group,
        },
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def group_delete(request, pk):
    """
    Delete a Django group.
    """
    group = get_object_or_404(
        Group,
        pk=pk,
    )

    if request.method == "POST":
        group_name = group.name

        group.delete()

        messages.success(
            request,
            f'Group "{group_name}" deleted successfully.',
        )

        return redirect(
            "permissions:group_list"
        )

    return render(
        request,
        "permissions/group/group_delete.html",
        {
            "group": group,
        },
    )


# ============================================================
# PERMISSION DASHBOARD
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def permission_dashboard(request):
    """
    Display all active URL permissions.
    """
    sync_url_permissions()

    url_permissions = (
        URLPermission.objects
        .filter(is_active=True)
        .prefetch_related(
            "can_view_groups",
            "can_edit_groups",
            "can_delete_groups",
            "can_create_groups",
        )
    )

    groups = Group.objects.all().order_by("name")

    permission_data = build_permission_data(
        url_permissions
    )

    context = {
        "permissions": permission_data,
        "groups": groups,
        "total_urls": len(permission_data),
        "active_groups": groups.count(),
    }

    return render(
        request,
        "permissions/dashboard.html",
        context,
    )


# ============================================================
# UPDATE SINGLE PERMISSION
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
@require_http_methods(["POST"])
def update_permission(request):
    """
    AJAX endpoint for updating one URL/group permission.
    """
    try:
        data = json.loads(
            request.body.decode("utf-8")
        )

        permission_id = data.get("permission_id")
        group_id = data.get("group_id")
        action = data.get("action")
        checked = data.get("checked")

        if not permission_id:
            return JsonResponse(
                {
                    "success": False,
                    "error": "permission_id is required.",
                },
                status=400,
            )

        if not group_id:
            return JsonResponse(
                {
                    "success": False,
                    "error": "group_id is required.",
                },
                status=400,
            )

        field_name = get_permission_field(action)

        if not field_name:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Invalid permission action.",
                },
                status=400,
            )

        url_permission = get_object_or_404(
            URLPermission,
            pk=permission_id,
            is_active=True,
        )

        group = get_object_or_404(
            Group,
            pk=group_id,
        )

        related_manager = getattr(
            url_permission,
            field_name,
        )

        if bool(checked):
            related_manager.add(group)
        else:
            related_manager.remove(group)

        return JsonResponse({
            "success": True,
            "message": "Permission updated successfully.",
            "permission_id": url_permission.id,
            "group_id": group.id,
            "action": action,
            "checked": bool(checked),
        })

    except json.JSONDecodeError:
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid JSON request.",
            },
            status=400,
        )

    except Exception as exc:
        return JsonResponse(
            {
                "success": False,
                "error": str(exc),
            },
            status=500,
        )


# ============================================================
# BULK PERMISSION UPDATE
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
@require_http_methods(["POST"])
def bulk_update_permissions(request):
    """
    Update one permission action for multiple URLs.
    """
    try:
        data = json.loads(
            request.body.decode("utf-8")
        )

        url_ids = data.get("url_ids", [])
        group_id = data.get("group_id")
        action = data.get("action")
        checked = data.get("checked")

        if not isinstance(url_ids, list):
            return JsonResponse(
                {
                    "success": False,
                    "error": "url_ids must be a list.",
                },
                status=400,
            )

        if not url_ids:
            return JsonResponse(
                {
                    "success": False,
                    "error": "No URLs selected.",
                },
                status=400,
            )

        field_name = get_permission_field(action)

        if not field_name:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Invalid permission action.",
                },
                status=400,
            )

        group = get_object_or_404(
            Group,
            pk=group_id,
        )

        url_permissions = (
            URLPermission.objects
            .filter(
                id__in=url_ids,
                is_active=True,
            )
        )

        updated_count = 0

        for url_permission in url_permissions:

            related_manager = getattr(
                url_permission,
                field_name,
            )

            if bool(checked):
                related_manager.add(group)
            else:
                related_manager.remove(group)

            updated_count += 1

        return JsonResponse({
            "success": True,
            "message": (
                f"{updated_count} URLs updated successfully."
            ),
            "updated_count": updated_count,
        })

    except json.JSONDecodeError:
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid JSON request.",
            },
            status=400,
        )

    except Exception as exc:
        return JsonResponse(
            {
                "success": False,
                "error": str(exc),
            },
            status=500,
        )


# ============================================================
# NO PERMISSION
# ============================================================

def no_permission(request):
    """
    Page displayed when a user has no permission.
    """
    return render(
        request,
        "permissions/no_permission.html",
    )


# ============================================================
# SYNC URLS
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
@require_http_methods(["POST"])
def sync_urls(request):
    """
    Synchronize URL permissions.
    """
    sync_url_permissions()

    messages.success(
        request,
        "All URLs synchronized successfully.",
    )

    return redirect(
        "permissions:dashboard"
    )


# ============================================================
# PERMISSION DETAIL
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def permission_detail(request, pk):
    """
    Display detailed permission information.
    """
    url_permission = get_object_or_404(
        URLPermission.objects.prefetch_related(
            "can_view_groups",
            "can_edit_groups",
            "can_delete_groups",
            "can_create_groups",
        ),
        pk=pk,
        is_active=True,
    )

    groups = Group.objects.all().order_by("name")

    return render(
        request,
        "permissions/permission_detail.html",
        {
            "permission": url_permission,
            "groups": groups,
        },
    )


# ============================================================
# PERMISSION LIST
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def permission_list(request):
    """
    Read-only URL permission list.
    """
    url_permissions = (
        URLPermission.objects
        .filter(is_active=True)
        .prefetch_related(
            "can_view_groups",
            "can_edit_groups",
            "can_delete_groups",
            "can_create_groups",
        )
    )

    permissions_data = build_permission_data(
        url_permissions
    )

    total_perm_entries = sum(
        len(item["can_view"])
        + len(item["can_edit"])
        + len(item["can_delete"])
        + len(item["can_create"])
        for item in permissions_data
    )

    context = {
        "permissions": permissions_data,
        "groups": Group.objects.all().order_by("name"),
        "active_permissions": len(permissions_data),
        "total_perm_entries": total_perm_entries,
    }

    return render(
        request,
        "permissions/permission_list.html",
        context,
    )


# ============================================================
# PERMISSIONS BY USER
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def permission_by_user(request):
    """
    Display URL permissions grouped by user.
    """

    users = (
        User.objects
        .filter(is_active=True)
        .prefetch_related("groups")
        .order_by("username")
    )

    url_permissions = list(
        URLPermission.objects
        .filter(is_active=True)
        .prefetch_related(
            "can_view_groups",
            "can_edit_groups",
            "can_delete_groups",
            "can_create_groups",
        )
    )

    total_urls = len(url_permissions)

    users_data = []

    users_with_permissions = 0
    users_without_permissions = 0

    total_view_perms = 0
    total_edit_perms = 0
    total_delete_perms = 0
    total_create_perms = 0

    for user in users:

        group_ids = {
            group.id
            for group in user.groups.all()
        }

        group_names = [
            group.name
            for group in user.groups.all()
        ]

        if user.is_superuser:

            view_urls = [
                permission.url_name
                for permission in url_permissions
            ]

            edit_urls = view_urls.copy()
            delete_urls = view_urls.copy()
            create_urls = view_urls.copy()

        else:

            view_urls = []
            edit_urls = []
            delete_urls = []
            create_urls = []

            for permission in url_permissions:

                if any(
                    group.id in group_ids
                    for group in permission.can_view_groups.all()
                ):
                    view_urls.append(
                        permission.url_name
                    )

                if any(
                    group.id in group_ids
                    for group in permission.can_edit_groups.all()
                ):
                    edit_urls.append(
                        permission.url_name
                    )

                if any(
                    group.id in group_ids
                    for group in permission.can_delete_groups.all()
                ):
                    delete_urls.append(
                        permission.url_name
                    )

                if any(
                    group.id in group_ids
                    for group in permission.can_create_groups.all()
                ):
                    create_urls.append(
                        permission.url_name
                    )

        view_count = len(view_urls)
        edit_count = len(edit_urls)
        delete_count = len(delete_urls)
        create_count = len(create_urls)

        total_permissions = (
            view_count
            + edit_count
            + delete_count
            + create_count
        )

        if total_permissions:
            users_with_permissions += 1
        else:
            users_without_permissions += 1

        total_view_perms += view_count
        total_edit_perms += edit_count
        total_delete_perms += delete_count
        total_create_perms += create_count

        users_data.append({
            "id": user.id,
            "username": user.username,
            "email": user.email or "No email",
            "is_active": user.is_active,
            "is_superuser": user.is_superuser,
            "is_staff": user.is_staff,
            "groups": group_names,
            "group_ids": list(group_ids),
            "view_count": view_count,
            "edit_count": edit_count,
            "delete_count": delete_count,
            "create_count": create_count,
            "total_permissions": total_permissions,
            "view_urls": view_urls[:5],
            "edit_urls": edit_urls[:5],
            "delete_urls": delete_urls[:5],
            "create_urls": create_urls[:5],
        })

    most_permissions_user = (
        max(
            users_data,
            key=lambda item: item["total_permissions"],
        )["username"]
        if users_data
        else None
    )

    least_permissions_user = (
        min(
            users_data,
            key=lambda item: item["total_permissions"],
        )["username"]
        if users_data
        else None
    )

    context = {
        "users_data": users_data,
        "total_users": len(users_data),
        "users_with_permissions": users_with_permissions,
        "users_without_permissions": users_without_permissions,
        "total_urls": total_urls,
        "groups": Group.objects.all().order_by("name"),
        "most_permissions_user": most_permissions_user,
        "least_permissions_user": least_permissions_user,
        "total_view_perms": total_view_perms,
        "total_edit_perms": total_edit_perms,
        "total_delete_perms": total_delete_perms,
        "total_create_perms": total_create_perms,
    }

    return render(
        request,
        "permissions/permission_by_user.html",
        context,
    )


# ============================================================
# PERMISSIONS BY GROUP
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def permission_by_group(request):
    """
    Display permissions grouped by Django group.
    """

    groups = list(
        Group.objects
        .annotate(
            user_count=Count(
                "user",
                filter=Q(user__is_active=True),
                distinct=True,
            )
        )
        .order_by("name")
    )

    url_permissions = list(
        URLPermission.objects
        .filter(is_active=True)
        .prefetch_related(
            "can_view_groups",
            "can_edit_groups",
            "can_delete_groups",
            "can_create_groups",
        )
    )

    total_groups = len(groups)
    total_urls = len(url_permissions)

    groups_data = []

    total_view_perms = 0
    total_edit_perms = 0
    total_delete_perms = 0
    total_create_perms = 0

    for group in groups:

        view_urls = []
        edit_urls = []
        delete_urls = []
        create_urls = []

        for permission in url_permissions:

            if group in permission.can_view_groups.all():
                view_urls.append(
                    permission.url_name
                )

            if group in permission.can_edit_groups.all():
                edit_urls.append(
                    permission.url_name
                )

            if group in permission.can_delete_groups.all():
                delete_urls.append(
                    permission.url_name
                )

            if group in permission.can_create_groups.all():
                create_urls.append(
                    permission.url_name
                )

        view_count = len(view_urls)
        edit_count = len(edit_urls)
        delete_count = len(delete_urls)
        create_count = len(create_urls)

        total_permissions = (
            view_count
            + edit_count
            + delete_count
            + create_count
        )

        access_level = get_access_level(
            view_count,
            edit_count,
            delete_count,
            create_count,
        )

        max_possible = total_urls * 4

        coverage_percentage = (
            total_permissions / max_possible * 100
            if max_possible
            else 0
        )

        total_view_perms += view_count
        total_edit_perms += edit_count
        total_delete_perms += delete_count
        total_create_perms += create_count

        groups_data.append({
            "id": group.id,
            "name": group.name,
            "user_count": group.user_count,
            "view_count": view_count,
            "edit_count": edit_count,
            "delete_count": delete_count,
            "create_count": create_count,
            "total_permissions": total_permissions,
            "coverage_percentage": round(
                coverage_percentage,
                2,
            ),
            "access_level": access_level,
            "view_urls": view_urls[:5],
            "edit_urls": edit_urls[:5],
            "delete_urls": delete_urls[:5],
            "create_urls": create_urls[:5],
            "is_default": group.name in DEFAULT_GROUPS,
            "is_system": group.name in SYSTEM_GROUPS,
        })

    groups_with_permissions = sum(
        item["total_permissions"] > 0
        for item in groups_data
    )

    groups_without_permissions = (
        total_groups - groups_with_permissions
    )

    if groups_data:

        most_powerful_group = max(
            groups_data,
            key=lambda item: item["total_permissions"],
        )

        least_powerful_group = min(
            groups_data,
            key=lambda item: item["total_permissions"],
        )

        most_powerful_group_name = (
            most_powerful_group["name"]
        )

        least_powerful_group_name = (
            least_powerful_group["name"]
        )

        most_powerful_group_perms = (
            most_powerful_group["total_permissions"]
        )

        least_powerful_group_perms = (
            least_powerful_group["total_permissions"]
        )

    else:

        most_powerful_group_name = None
        least_powerful_group_name = None
        most_powerful_group_perms = 0
        least_powerful_group_perms = 0

    url_permission_data = build_permission_data(
        url_permissions
    )

    context = {
        "groups_data": groups_data,
        "groups": groups,
        "total_groups": total_groups,
        "total_urls": total_urls,
        "groups_with_permissions": groups_with_permissions,
        "groups_without_permissions": groups_without_permissions,
        "total_view_perms": total_view_perms,
        "total_edit_perms": total_edit_perms,
        "total_delete_perms": total_delete_perms,
        "total_create_perms": total_create_perms,
        "url_permissions": url_permission_data,
        "most_powerful_group": most_powerful_group_name,
        "least_powerful_group": least_powerful_group_name,
        "most_powerful_group_perms": most_powerful_group_perms,
        "least_powerful_group_perms": least_powerful_group_perms,
    }

    return render(
        request,
        "permissions/permission_by_group.html",
        context,
    )


# ============================================================
# DJANGO GROUP PERMISSIONS
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def group_permissions_list(request, group_id):
    """
    Display Django permissions assigned to a group.
    """

    group = get_object_or_404(
        Group,
        pk=group_id,
    )

    permissions = (
        group.permissions
        .select_related("content_type")
        .order_by(
            "content_type__app_label",
            "content_type__model",
            "codename",
        )
    )

    search_query = request.GET.get(
        "search",
        "",
    ).strip()

    if search_query:

        permissions = permissions.filter(
            Q(name__icontains=search_query)
            | Q(codename__icontains=search_query)
        )

    paginator = Paginator(
        permissions,
        10,
    )

    page_obj = paginator.get_page(
        request.GET.get("page", 1)
    )

    context = {
        "group": group,
        "permissions": page_obj,
        "total_permissions": permissions.count(),
        "search_query": search_query,
        "page_obj": page_obj,
        "is_paginated": page_obj.has_other_pages(),
    }

    return render(
        request,
        "permissions/group_permissions_list.html",
        context,
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def remove_all_group_permissions(request, group_id):
    """
    Remove all Django permissions from a group.
    """

    group = get_object_or_404(
        Group,
        pk=group_id,
    )

    if request.method == "POST":

        count = group.permissions.count()

        group.permissions.clear()

        messages.success(
            request,
            (
                f'{count} permissions removed from '
                f'"{group.name}" group.'
            ),
        )

        return redirect(
            "permissions:group_list"
        )

    return render(
        request,
        "permissions/remove_all_confirm.html",
        {
            "group": group,
            "permission_count": group.permissions.count(),
        },
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def remove_group_permission(
    request,
    group_id,
    permission_id,
):
    """
    Remove one Django permission from a group.
    """

    group = get_object_or_404(
        Group,
        pk=group_id,
    )

    permission = get_object_or_404(
        Permission,
        pk=permission_id,
    )

    if request.method == "POST":

        group.permissions.remove(
            permission
        )

        messages.success(
            request,
            (
                f'"{permission.name}" permission removed '
                f'from "{group.name}" group.'
            ),
        )

        return redirect(
            "permissions:group_permissions_list",
            group_id=group.id,
        )

    return render(
        request,
        "permissions/remove_permission_confirm.html",
        {
            "group": group,
            "permission": permission,
        },
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def remove_multiple_group_permissions(
    request,
    group_id,
):
    """
    Remove multiple Django permissions from a group.
    """

    group = get_object_or_404(
        Group,
        pk=group_id,
    )

    if request.method == "POST":

        permission_ids = request.POST.getlist(
            "permission_ids"
        )

        if permission_ids:

            permissions = Permission.objects.filter(
                id__in=permission_ids
            )

            count = permissions.count()

            group.permissions.remove(
                *permissions
            )

            messages.success(
                request,
                (
                    f"{count} permissions removed "
                    f'from "{group.name}" group.'
                ),
            )

        else:

            messages.warning(
                request,
                "No permissions selected.",
            )

        return redirect(
            "permissions:group_permissions_list",
            group_id=group.id,
        )

    current_permissions = (
        group.permissions
        .select_related("content_type")
        .order_by(
            "content_type__app_label",
            "content_type__model",
            "codename",
        )
    )

    return render(
        request,
        "permissions/remove_multiple_permissions.html",
        {
            "group": group,
            "permissions": current_permissions,
            "total_permissions": current_permissions.count(),
        },
    )


# ============================================================
# ROLE GROUP
# ============================================================

@login_required
@user_passes_test(is_superuser_or_admin)
def role_group_list(request):
    """
    Display all role groups.
    """

    role_groups = (
        RoleGroup.objects
        .select_related("django_group")
        .order_by(
            "priority",
            "display_name",
        )
    )

    return render(
        request,
        "permissions/role_group_list.html",
        {
            "title": "Role Groups",
            "role_groups": role_groups,
        },
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def role_group_create(request):
    """
    Create a role group.
    """

    if request.method == "POST":

        form = RoleGroupForm(
            request.POST
        )

        if form.is_valid():

            role_group = form.save()

            messages.success(
                request,
                (
                    f'Role Group "{role_group.display_name}" '
                    "created successfully."
                ),
            )

            return redirect(
                "permissions:role_group_list"
            )

        messages.error(
            request,
            "Please correct the errors below.",
        )

    else:

        form = RoleGroupForm()

    return render(
        request,
        "permissions/role_group_form.html",
        {
            "title": "Add Role Group",
            "form": form,
            "is_create": True,
        },
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def role_group_update(request, pk):
    """
    Update a role group.
    """

    role_group = get_object_or_404(
        RoleGroup,
        pk=pk,
    )

    if request.method == "POST":

        form = RoleGroupForm(
            request.POST,
            instance=role_group,
        )

        if form.is_valid():

            updated_role = form.save()

            messages.success(
                request,
                (
                    f'Role Group "{updated_role.display_name}" '
                    "updated successfully."
                ),
            )

            return redirect(
                "permissions:role_group_list"
            )

        messages.error(
            request,
            "Please correct the errors below.",
        )

    else:

        form = RoleGroupForm(
            instance=role_group
        )

    return render(
        request,
        "permissions/role_group_form.html",
        {
            "title": "Update Role Group",
            "form": form,
            "role_group": role_group,
            "is_update": True,
        },
    )


@login_required
@user_passes_test(is_superuser_or_admin)
def role_group_delete(request, pk):
    """
    Delete a role group safely.
    """

    role_group = get_object_or_404(
        RoleGroup,
        pk=pk,
    )

    if request.method == "POST":

        if role_group.user_profiles.exists(): # type: ignore

            messages.error(
                request,
                (
                    f'Cannot delete "{role_group.display_name}" '
                    "because it is assigned to user profiles."
                ),
            )

            return redirect(
                "permissions:role_group_list"
            )

        if (
            role_group.django_group
            and role_group.django_group.user_set.exists()
        ):

            messages.error(
                request,
                (
                    f'Cannot delete "{role_group.display_name}" '
                    "because it is assigned to users."
                ),
            )

            return redirect(
                "permissions:role_group_list"
            )

        display_name = role_group.display_name

        role_group.delete()

        messages.success(
            request,
            (
                f'Role Group "{display_name}" '
                "deleted successfully."
            ),
        )

        return redirect(
            "permissions:role_group_list"
        )

    return render(
        request,
        "permissions/role_group_confirm_delete.html",
        {
            "title": "Delete Role Group",
            "role_group": role_group,
        },
    )

