# permissions/management/commands/setup_permissions.py

from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from permissions.models import URLPermission, RoleGroup

class Command(BaseCommand):
    help = 'Setup default permissions and groups'
    
    def handle(self, *args, **options):
        # Groups তৈরি
        groups = ['Admin', 'Manager', 'Accountant', 'Staff', 'Viewer']
        for group_name in groups:
            Group.objects.get_or_create(name=group_name)
            self.stdout.write(f'Group created: {group_name}')
        
        self.stdout.write(self.style.SUCCESS('Permissions setup completed successfully!'))