from django.contrib import admin
from django.contrib.auth.models import Group

# Register your models here.
# permissions/admin.py

from django.contrib import admin
from .models import URLPermission, RoleGroup

@admin.register(URLPermission)
class URLPermissionAdmin(admin.ModelAdmin):
    list_display = ['url_name', 'url_path', 'is_active', 'created_at']
    list_filter = ['is_active', 'can_view_groups', 'can_edit_groups']
    search_fields = ['url_name', 'url_path', 'description']
    filter_horizontal = ['can_view_groups', 'can_edit_groups', 'can_delete_groups', 'can_create_groups']
    
    fieldsets = (
        ('URL Information', {
            'fields': ('url_name', 'url_path', 'description')
        }),
        ('Permissions', {
            'fields': ('can_view_groups', 'can_edit_groups', 'can_delete_groups', 'can_create_groups')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )

@admin.register(RoleGroup)
class RoleGroupAdmin(admin.ModelAdmin):
    list_display = ['django_group', 'display_name', 'priority', 'is_active']
    list_editable = ['priority', 'is_active']
    
    
admin.site.unregister(Group)

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('django_group',)    