from django.db import models

# Create your models here.
class App(models.Model):
    app_name = models.CharField(max_length=100, unique=True)
    app_code = models.CharField(max_length=20, unique=True)
    icon = models.CharField(max_length=50, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.app_name
    
    
class AppPage(models.Model):
    app = models.ForeignKey(
        App,
        on_delete=models.CASCADE,
        related_name="pages"
    )
    page_name = models.CharField(max_length=100)
    url_name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('app', 'page_name')

    def __str__(self):
        return f"{self.app.app_name} - {self.page_name}"
    
class Role(models.Model):
    role_name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.role_name

class RoleAppPermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    app = models.ForeignKey(App, on_delete=models.CASCADE)

    can_access = models.BooleanField(default=False)

    class Meta:
        unique_together = ('role', 'app')

    def __str__(self):
        return f"{self.role.role_name} - {self.app.app_name}"      

class RolePagePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    page = models.ForeignKey(AppPage, on_delete=models.CASCADE)

    can_view = models.BooleanField(default=False)
    can_add = models.BooleanField(default=False)
    can_edit = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)

    class Meta:
        unique_together = ('role', 'page')

    def __str__(self):
        return f"{self.role.role_name} - {self.page.page_name}"    
    
from django.contrib.auth.models import User

class UserRole(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.user.username} - {self.role.role_name}"    
          