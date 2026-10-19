# permissions/models.py

from django.contrib.auth.models import Group
from django.db import models
from django.urls import reverse


class URLPermission(models.Model):
    """
    Stores permission rules for individual URLs.
    """

    # =========================================================
    # URL INFORMATION
    # =========================================================

    url_name = models.CharField(
        max_length=200,
        unique=True,
        db_index=True,
        help_text="Unique URL name, e.g. account:dashboard",
    )

    url_path = models.CharField(
        max_length=500,
        unique=True,          # ✅ যোগ করা
        db_index=True,
        help_text="Resolved URL path, e.g. /account/dashboard/",
    )

    description = models.TextField(blank=True, default="")

    # =========================================================
    # PERMISSIONS (M2M)
    # =========================================================

    can_view_groups = models.ManyToManyField(
        Group, related_name="can_view_urls", blank=True,
        verbose_name="Groups that can view",
    )
    can_create_groups = models.ManyToManyField(
        Group, related_name="can_create_urls", blank=True,
        verbose_name="Groups that can create",
    )
    can_edit_groups = models.ManyToManyField(
        Group, related_name="can_edit_urls", blank=True,
        verbose_name="Groups that can edit",
    )
    can_delete_groups = models.ManyToManyField(
        Group, related_name="can_delete_urls", blank=True,
        verbose_name="Groups that can delete",
    )

    # =========================================================
    # STATUS
    # =========================================================

    is_active = models.BooleanField(default=True, db_index=True)

    # =========================================================
    # TIMESTAMPS
    # =========================================================

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # =========================================================
    # META
    # =========================================================

    class Meta:
        ordering = ["url_name"]
        verbose_name = "URL Permission"
        verbose_name_plural = "URL Permissions"
        indexes = [
            models.Index(fields=["is_active", "url_name"],
                         name="urlperm_active_name_idx"),
            models.Index(fields=["is_active", "url_path"],
                         name="urlperm_active_path_idx"),
        ]

    def __str__(self):
        return f"{self.url_name} -> {self.url_path}"

    def get_absolute_url(self):
        try:
            return reverse(
                "permissions:permission_detail",
                kwargs={"pk": self.pk},
            )
        except Exception:
            return ""

    # =========================================================
    # PERMISSION HELPERS — ✅ fixed
    # =========================================================

    def _has_group_permission(self, user, m2m_field_name):
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        group_ids = user.groups.values_list("id", flat=True)
        return getattr(self, m2m_field_name).filter(
            id__in=group_ids
        ).exists()

    def has_view_permission(self, user):
        return self._has_group_permission(user, "can_view_groups")

    def has_create_permission(self, user):
        return self._has_group_permission(user, "can_create_groups")

    def has_edit_permission(self, user):
        return self._has_group_permission(user, "can_edit_groups")

    def has_delete_permission(self, user):
        return self._has_group_permission(user, "can_delete_groups")

    # =========================================================
    # PERMISSION SUMMARY
    # =========================================================

    def get_permission_summary(self):
        return {
            "view": self.can_view_groups.count(),
            "create": self.can_create_groups.count(),
            "edit": self.can_edit_groups.count(),
            "delete": self.can_delete_groups.count(),
        }


class RoleGroup(models.Model):
    """
    Application-level role definition linked to a Django Group.
    """

    class Priority(models.IntegerChoices):
        VERY_LOW = 0, "Very Low"
        LOW = 1, "Low"
        MEDIUM_LOW = 2, "Medium Low"
        MEDIUM = 3, "Medium"
        MEDIUM_HIGH = 4, "Medium High"
        HIGH = 5, "High"
        VERY_HIGH = 6, "Very High"
        CRITICAL = 7, "Critical"
        VERY_CRITICAL = 8, "Very Critical"
        MAXIMUM = 9, "Maximum"
        ULTIMATE = 10, "Ultimate"

    django_group = models.OneToOneField(
        Group,
        on_delete=models.CASCADE,   # ✅ SET_NULL → CASCADE
        null=True,
        blank=True,
        related_name="role_group",
    )

    display_name = models.CharField(
        max_length=100, unique=True, db_index=True,
    )

    description = models.TextField(blank=True, default="")

    priority = models.PositiveSmallIntegerField(
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )

    is_active = models.BooleanField(default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-priority", "display_name"]
        verbose_name = "Role Group"
        verbose_name_plural = "Role Groups"
        indexes = [
            models.Index(fields=["is_active", "-priority"],
                         name="rolegroup_active_priority_idx"),
        ]

    def __str__(self):
        return self.display_name or "Unnamed Role Group"

    @property
    def group_name(self):
        return self.django_group.name if self.django_group else ""

    @property
    def user_count(self):
        if not self.django_group:
            return 0
        return self.django_group.user_set.count()