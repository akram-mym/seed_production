import os
from django.db import models
from django.contrib.auth.models import User

from django.db import models
from django.contrib.auth.models import User


# Company model
class Company(models.Model):
    com_id = models.CharField(max_length=20, primary_key=True)
    cname = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.com_id
# -------------------------------
# Byear Model
# -------------------------------
class Byear(models.Model):
    byear = models.CharField(max_length=20,primary_key=True)
    com_id = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.byear}"


# -------------------------------
# BlockName Model
# -------------------------------
DIV_INFO = [
    ('SP', 'Seed Production'),
    ('SM', 'Seed Marketing'),
    ('OF', 'Office'),
]

class BlockName(models.Model):
    b_id = models.CharField(max_length=50, primary_key=True)
    b_name = models.CharField(max_length=200)
    b_land_Ac = models.DecimalField(max_digits=12, decimal_places=2)
    PerDecimal = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    b_des = models.TextField(blank=True, null=True)
    bso_email = models.EmailField(blank=True, null=True)
    state = models.CharField(max_length=100, default='ON')
    rlpay_day = models.CharField(max_length=100, blank=True, null=True, default='Sunday')
    land_update = models.DecimalField(max_digits=12, decimal_places=2)
    division = models.CharField(max_length=100, choices=DIV_INFO, default='SP')
    emailst = models.EmailField(blank=True, null=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE, db_column='com_id')

    def __str__(self):
        return f"{self.b_name}"


# -------------------------------
# employee_info
# -------------------------------
class Employee_Info(models.Model):
    em_Id = models.CharField(max_length=10, primary_key=True)  # Set as primary key
    em_Name = models.CharField(max_length=40)
    em_Mobile = models.CharField(max_length=14)
    em_Salary = models.CharField(max_length=10)
    em_Email = models.EmailField(max_length=40)
    em_Birth_Date = models.DateField()
    em_Join_Date = models.DateField()
    em_Desin = models.CharField(max_length=20)
    em_Dept = models.CharField(max_length=20)
    com_id = models.CharField(max_length=20)

    def __str__(self):
        return self.em_Id



#===================
# Private Settings
#===================
from django.db import models
from django.contrib.auth.models import User

class PrivacySettings(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='privacy'
    )

    show_email = models.BooleanField(default=True)
    show_mobile = models.BooleanField(default=True)
    show_profile = models.BooleanField(default=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Privacy Settings - {self.user.username}"




# -------------------------------
# UserProfile Model
# -------------------------------
class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )    
    login_emp = models.CharField(max_length=20,        
        blank=True,
        null=True          
    )
    blockid = models.CharField(max_length=20,        
        blank=True,
        null=True          
    )
    app_page = models.CharField(max_length=50,        
        blank=True,
        null=True          
    )
    byear = models.CharField(max_length=50,        
        blank=True,
        null=True          
    )
    per_decimal= models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    com_id = models.ForeignKey('account.Company', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Profile of {self.user.username}"


    def profile_image_url(self):
        """Returns safe URL for profile image."""
        if self.profile_image:
            return self.profile_image.url
        return '/static/images/default_profile.png'  # adjust as needed

    def __str__(self):
        return f"Profile of {self.user.username}"

# -------------------------------
# Category Model
# -------------------------------
from django.db import models
import re

class Category(models.Model):
    catagory_id = models.CharField(max_length=20, blank=True,null=True, verbose_name="Category ID")  
    catagory = models.CharField(max_length=100, verbose_name="Category Name")
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")
    
    def save(self, *args, **kwargs):
        # Auto-generate catagory_id from catagory name initials
        if self.catagory and not self.catagory_id:
            # Clean the category name and get initials
            cleaned_name = re.sub(r'[^\w\s]', '', self.catagory)  # Remove special characters
            words = cleaned_name.split()
            
            # Generate initials (first letter of each word)
            initials = ''.join(word[0].upper() for word in words if word)
            
            # If initials are too short, use first 3 letters
            if len(initials) < 2:
                initials = cleaned_name[:3].upper()
            
            # Add company prefix if com_id exists
            if self.com_id:
                self.catagory_id = f"{self.com_id}_{initials}"
            else:
                self.catagory_id = initials
        
        # Ensure category_id is unique within company
        if self.pk is None:  # New instance
            original_id = self.catagory_id
            counter = 1
            while Category.objects.filter(catagory_id=self.catagory_id, com_id=self.com_id).exists():
                self.catagory_id = f"{original_id}_{counter}"
                counter += 1
        
        super().save(*args, **kwargs)

    def __str__(self):
        # This will display in forms and admin
        return f"{self.catagory_id} - {self.catagory}"
    
    @property
    def display_name(self):
        """Return a formatted display name"""
        return f"{self.catagory}"
    
    @property
    def full_display(self):
        """Return full formatted string"""
        return f"{self.catagory_id} - {self.catagory}"

    class Meta:
        db_table = 'category'
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ['catagory']
        unique_together = [['catagory', 'com_id']]  # Ensure unique category per company
        
        # Add indexes for better performance
        indexes = [
            models.Index(fields=['catagory_id']),
            models.Index(fields=['catagory']),
            models.Index(fields=['com_id']),
        ]

#========================
# Model Land lord
#========================

from django.db import models
from django.utils.deconstruct import deconstructible

# Callable for photo upload
@deconstructible
class LLordPhotoPath:
    def __init__(self, sub_path='LLord_photo/'):
        self.sub_path = sub_path

    def __call__(self, instance, filename):
        ext = filename.split('.')[-1]  # get original extension
        # rename file to LLordID.extension
        filename = f"{instance.LLordID}.{ext}"
        return os.path.join(self.sub_path, filename)
    
class Landlord(models.Model):
    LLordID = models.CharField(max_length=50, primary_key=True)
    b_id = models.CharField(max_length=20, default="N/A")
    LName = models.CharField(max_length=100)
    FName = models.CharField(max_length=100, blank=True, null=True)
    Address = models.TextField(blank=True, null=True)
    LMobile = models.CharField(max_length=20, blank=True, null=True)

    photo = models.ImageField(upload_to=LLordPhotoPath(), blank=True, null=True)

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='catagory_id',
        related_name='landlords'
    )

    status = models.CharField(max_length=20, default='ON', blank=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    class Meta:
        db_table = 'landlord'

    def delete(self, *args, **kwargs):
        if self.photo:
            self.photo.delete(save=False)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.LName} ({self.LLordID})"


class Head(models.Model):
    id = models.AutoField(primary_key=True)
    h_code = models.CharField(max_length=50)
    h_name = models.CharField(max_length=200, unique=True)
    com_id = models.ForeignKey(
        'account.Company',
        on_delete=models.CASCADE,
        related_name='company_heads'
    )

    class Meta:
        db_table = 'head'
        unique_together = ('h_name', 'com_id')  # optional: ensure unique per head

    def __str__(self):
        return f"{self.h_code} - {self.h_name}"


class SubHead(models.Model):
    id = models.AutoField(primary_key=True)
    head_code = models.ForeignKey(
        'account.Head',
        on_delete=models.CASCADE,
        related_name='subheads'
    )
    sub_code = models.CharField(max_length=50)
    sub_name = models.CharField(max_length=200)
    com_id = models.ForeignKey(
        'account.Company',
        on_delete=models.CASCADE,
        related_name='company_subheads'
    )

    class Meta:
        db_table = 'subhead'
        unique_together = ('head_code', 'sub_name','com_id')  # optional: ensure unique per head

    def __str__(self):
        return f"{self.sub_code} - {self.sub_name}"

