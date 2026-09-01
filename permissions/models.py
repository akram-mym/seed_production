# permissions/models.py

from django.contrib.auth.models import Group
from django.db import models
from django.urls import reverse


class URLPermission(models.Model):
    """
    Stores permission rules for individual URLs.

    Each URL can have separate permissions for:
    - View
    - Create
    - Edit
    - Delete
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
        db_index=True,
        help_text="Resolved URL path, e.g. /account/dashboard/",
    )

    description = models.TextField(
        blank=True,
        default="",
        help_text="Description of what this URL does.",
    )

    # =========================================================
    # VIEW PERMISSION
    # =========================================================

    can_view_groups = models.ManyToManyField(
        Group,
        related_name="can_view_urls",
        blank=True,
        verbose_name="Groups that can view",
    )

    # =========================================================
    # CREATE PERMISSION
    # =========================================================

    can_create_groups = models.ManyToManyField(
        Group,
        related_name="can_create_urls",
        blank=True,
        verbose_name="Groups that can create",
    )

    # =========================================================
    # EDIT PERMISSION
    # =========================================================

    can_edit_groups = models.ManyToManyField(
        Group,
        related_name="can_edit_urls",
        blank=True,
        verbose_name="Groups that can edit",
    )

    # =========================================================
    # DELETE PERMISSION
    # =========================================================

    can_delete_groups = models.ManyToManyField(
        Group,
        related_name="can_delete_urls",
        blank=True,
        verbose_name="Groups that can delete",
    )

    # =========================================================
    # STATUS
    # =========================================================

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether this URL permission is active.",
    )

    # =========================================================
    # TIMESTAMPS
    # =========================================================

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    # =========================================================
    # META
    # =========================================================

    class Meta:
        ordering = ["url_name"]

        verbose_name = "URL Permission"
        verbose_name_plural = "URL Permissions"

        indexes = [
            models.Index(
                fields=["is_active", "url_name"],
                name="urlperm_active_name_idx",
            ),
            models.Index(
                fields=["is_active", "url_path"],
                name="urlperm_active_path_idx",
            ),
        ]

    # =========================================================
    # STRING
    # =========================================================

    def __str__(self):
        return f"{self.url_name} → {self.url_path}"

    # =========================================================
    # ABSOLUTE URL
    # =========================================================

    def get_absolute_url(self):
        return reverse(
            "permissions:permission_detail",
            kwargs={"pk": self.pk},
        )

    # =========================================================
    # PERMISSION HELPERS
    # =========================================================

    def has_view_permission(self, user):
        """
        Check whether a user can view this URL.
        """

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        return self.can_view_groups.filter(
            user=user
        ).exists()

    def has_create_permission(self, user):
        """
        Check whether a user can create through this URL.
        """

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        return self.can_create_groups.filter(
            user=user
        ).exists()

    def has_edit_permission(self, user):
        """
        Check whether a user can edit through this URL.
        """

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        return self.can_edit_groups.filter(
            user=user
        ).exists()

    def has_delete_permission(self, user):
        """
        Check whether a user can delete through this URL.
        """

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        return self.can_delete_groups.filter(
            user=user
        ).exists()

    # =========================================================
    # PERMISSION SUMMARY
    # =========================================================

    def get_permission_summary(self):
        """
        Return permission group counts for this URL.
        """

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

    # =========================================================
    # PRIORITY
    # =========================================================

    PRIORITY_VERY_LOW = 0
    PRIORITY_LOW = 1
    PRIORITY_MEDIUM_LOW = 2
    PRIORITY_MEDIUM = 3
    PRIORITY_MEDIUM_HIGH = 4
    PRIORITY_HIGH = 5
    PRIORITY_VERY_HIGH = 6
    PRIORITY_CRITICAL = 7
    PRIORITY_VERY_CRITICAL = 8
    PRIORITY_MAXIMUM = 9
    PRIORITY_ULTIMATE = 10

    PRIORITY_CHOICES = (
        (PRIORITY_VERY_LOW, "Very Low"),
        (PRIORITY_LOW, "Low"),
        (PRIORITY_MEDIUM_LOW, "Medium Low"),
        (PRIORITY_MEDIUM, "Medium"),
        (PRIORITY_MEDIUM_HIGH, "Medium High"),
        (PRIORITY_HIGH, "High"),
        (PRIORITY_VERY_HIGH, "Very High"),
        (PRIORITY_CRITICAL, "Critical"),
        (PRIORITY_VERY_CRITICAL, "Very Critical"),
        (PRIORITY_MAXIMUM, "Maximum"),
        (PRIORITY_ULTIMATE, "Ultimate"),
    )

    # =========================================================
    # DJANGO GROUP
    # =========================================================

    django_group = models.OneToOneField(
        Group,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="role_group",
    )

    # =========================================================
    # ROLE INFORMATION
    # =========================================================

    display_name = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    priority = models.PositiveSmallIntegerField(
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
        db_index=True,
        help_text="Higher priority means greater importance.",
    )

    # =========================================================
    # STATUS
    # =========================================================

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    # =========================================================
    # TIMESTAMPS
    # =========================================================

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    # =========================================================
    # META
    # =========================================================

    class Meta:
        ordering = [
            "-priority",
            "display_name",
        ]

        verbose_name = "Role Group"
        verbose_name_plural = "Role Groups"

        indexes = [
            models.Index(
                fields=["is_active", "-priority"],
                name="rolegroup_active_priority_idx",
            ),
        ]

    # =========================================================
    # STRING
    # =========================================================

    def __str__(self):
        return self.display_name or "Unnamed Role Group"

    # =========================================================
    # HELPERS
    # =========================================================

    @property
    def group_name(self):
        """
        Return the related Django group name.
        """
        return (
            self.django_group.name
            if self.django_group
            else ""
        )

    @property
    def user_count(self):
        """
        Number of users belonging to this role's Django group.
        """

        if not self.django_group:
            return 0

        return self.django_group.user_set.count()