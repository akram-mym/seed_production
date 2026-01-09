from django.db import models

# Create your models here.

from django.db import models
from account.models import Company, Employee_Info, UserProfile

class Zilla(models.Model):
    name = models.CharField(max_length=100)
    zilla_code = models.CharField(
        max_length=10, 
        primary_key=True,
        verbose_name="Zilla Code",
        unique=True  # Explicit unique constraint
    )
    
    class Meta:
        verbose_name = "Zilla"
        verbose_name_plural = "Zillas"
        ordering = ['name']  # Default ordering
    
    def __str__(self):
        return self.name


class Upazila(models.Model):
    name = models.CharField(max_length=100)
    upa_code = models.CharField(
        max_length=10, 
        primary_key=True,
        verbose_name="Upazila Code"
    )
    zilla = models.ForeignKey(
        'Zilla', 
        on_delete=models.CASCADE,
        related_name='upazilas',  # Add related name for reverse lookup
        verbose_name="Parent Zilla"
    )
    
    class Meta:
        verbose_name = "Upazila"
        verbose_name_plural = "Upazilas"
        ordering = ['name']
        # Optional: Ensure unique constraint for name within zilla
        # constraints = [
        #     models.UniqueConstraint(
        #         fields=['zilla', 'name'], 
        #         name='unique_upazila_per_zilla'
        #     )
        # ]
    
    def __str__(self):
        return f"{self.name} ({self.zilla.name})"  # More informative
    
class Farmer(models.Model):
    name = models.CharField(max_length=100)
    farmer_code = models.CharField(
        max_length=15,
        primary_key=True,
        verbose_name="Farmer Code"
    )
    upazila = models.ForeignKey(
        'Upazila',
        on_delete=models.CASCADE,
        related_name='farmers',
        verbose_name="Upazila"
    )
    mobile = models.CharField(max_length=20, blank=True, null=True)    
    mobile1 = models.CharField(max_length=20, blank=True, null=True)
    location_bazar = models.CharField(max_length=150, blank=True, null=True)
    village = models.CharField(max_length=150, blank=True, null=True)    
    # created_by = models.CharField(max_length=20,null=True,blank=True)
    created_by = models.ForeignKey(Employee_Info,on_delete=models.SET_NULL,null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    com_id = models.ForeignKey('account.Company',on_delete=models.CASCADE)
    
    
    class Meta:
        verbose_name = "Farmer"
        verbose_name_plural = "Farmers"
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.farmer_code})"    

class FarmerProductDetail(models.Model):
    id = models.AutoField(primary_key=True)
    farmer = models.ForeignKey(
        Farmer,
        on_delete=models.CASCADE,
        related_name='product_details',
        verbose_name="Farmer"
    )
    crop_name = models.CharField(max_length=100)
    land_decimal = models.DecimalField(max_digits=10, decimal_places=2)
    ps_time = models.TextField(blank=True, null=True)
    yield_detail = models.TextField(blank=True, null=True)
    note = models.TextField(blank=True, null=True)
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Farmer Product Detail"
        verbose_name_plural = "Farmer Product Details"
        ordering = ['farmer', 'crop_name']

    def __str__(self):
        return f"{self.crop_name} for {self.farmer.name}"   
    
    def save(self, *args, **kwargs):
        # If com_id is not set and we're saving through admin/form,
        # it will be set in the view. But if you want extra safety:
        if not self.com_id and hasattr(self, '_current_com_id'):
            self.com_id = self._current_com_id
        super().save(*args, **kwargs) 