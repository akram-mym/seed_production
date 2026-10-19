# permissions/admin.py

from django.contrib import admin
from django.contrib.auth.models import Group

from .models import RoleGroup, URLPermission


# ============================================================
# URLPermission Admin
# ============================================================

@admin.register(URLPermission)
class URLPermissionAdmin(admin.ModelAdmin):
    list_display = ("url_name", "url_path", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("url_name", "url_path", "description")
    filter_horizontal = (
        "can_view_groups",
        "can_create_groups",
        "can_edit_groups",
        "can_delete_groups",
    )
    readonly_fields = ("created_at", "updated_at")
    list_per_page = 50
    save_on_top = True

    fieldsets = (
        ("URL Information", {
            "fields": ("url_name", "url_path", "description"),
        }),
        ("Permissions", {
            "fields": (
                "can_view_groups",
                "can_create_groups",
                "can_edit_groups",
                "can_delete_groups",
            ),
        }),
        ("Status", {
            "fields": ("is_active",),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
        }),
    )


# ============================================================
# RoleGroup Admin
# ============================================================

@admin.register(RoleGroup)
class RoleGroupAdmin(admin.ModelAdmin):
    list_display = ("display_name", "django_group", "priority", "is_active")
    list_display_links = ("display_name",)
    list_editable = ("priority", "is_active")
    list_filter = ("is_active", "priority")
    search_fields = ("display_name", "description", "django_group__name")
    autocomplete_fields = ("django_group",)
    readonly_fields = ("created_at", "updated_at")
    list_per_page = 50
    save_on_top = True

    fieldsets = (
        ("Role Information", {
            "fields": ("display_name", "description", "priority"),
        }),
        ("Django Group", {
            "fields": ("django_group",),
        }),
        ("Status", {
            "fields": ("is_active",),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
        }),
    )


# ============================================================
# Group Admin (override default)
# ============================================================

try:
    admin.site.unregister(Group)
except admin.sites.NotRegistered:
    pass


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ("name", "user_count")
    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 50

    def user_count(self, obj):
        return obj.user_set.count()
    user_count.short_description = "Users"