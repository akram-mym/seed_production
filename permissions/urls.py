# permissions/urls.py

from django.urls import path

from . import views


app_name = "permissions"


urlpatterns = [

    # =========================================================
    # PERMISSION DASHBOARD
    # =========================================================

    path(
        "dashboard/",
        views.permission_dashboard,
        name="dashboard",
    ),


    # =========================================================
    # URL PERMISSIONS
    # =========================================================

    path(
        "list/",
        views.permission_list,
        name="permission_list",
    ),

    path(
        "by-user/",
        views.permission_by_user,
        name="permission_by_user",
    ),

    path(
        "by-group/",
        views.permission_by_group,
        name="permission_by_group",
    ),

    path(
        "permission/<int:pk>/",
        views.permission_detail,
        name="permission_detail",
    ),


    # =========================================================
    # PERMISSION UPDATE / SYNC
    # =========================================================

    path(
        "update-permission/",
        views.update_permission,
        name="update_permission",
    ),

    path(
        "bulk-update/",
        views.bulk_update_permissions,
        name="bulk_update",
    ),

    path(
        "sync-urls/",
        views.sync_urls,
        name="sync_urls",
    ),


    # =========================================================
    # NO PERMISSION
    # =========================================================

    path(
        "no-permission/",
        views.no_permission,
        name="no_permission",
    ),


    # =========================================================
    # DJANGO GROUP CRUD
    # =========================================================

    path(
        "groups/",
        views.group_list,
        name="group_list",
    ),

    path(
        "groups/create/",
        views.group_create,
        name="group_create",
    ),

    path(
        "groups/<int:pk>/edit/",
        views.group_update,
        name="group_update",
    ),

    path(
        "groups/<int:pk>/delete/",
        views.group_delete,
        name="group_delete",
    ),


    # =========================================================
    # GROUP DJANGO PERMISSIONS
    # =========================================================

    path(
        "groups/<int:group_id>/permissions/",
        views.group_permissions_list,
        name="group_permissions_list",
    ),

    path(
        "groups/<int:group_id>/permissions/<int:permission_id>/remove/",
        views.remove_group_permission,
        name="remove_group_permission",
    ),

    path(
        "groups/<int:group_id>/permissions/remove-multiple/",
        views.remove_multiple_group_permissions,
        name="remove_multiple_group_permissions",
    ),

    path(
        "groups/<int:group_id>/permissions/remove-all/",
        views.remove_all_group_permissions,
        name="remove_all_group_permissions",
    ),


    # =========================================================
    # ROLE GROUPS
    # =========================================================

    path(
        "role-groups/",
        views.role_group_list,
        name="role_group_list",
    ),

    path(
        "role-groups/create/",
        views.role_group_create,
        name="role_group_create",
    ),

    path(
        "role-groups/<int:pk>/edit/",
        views.role_group_update,
        name="role_group_update",
    ),

    path(
        "role-groups/<int:pk>/delete/",
        views.role_group_delete,
        name="role_group_delete",
    ),
]