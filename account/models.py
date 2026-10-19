# account/models.py

import os
import re
from decimal import Decimal

from django.db import models, transaction
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.deconstruct import deconstructible
from PIL import Image

from permissions.models import RoleGroup


# ============================================================================
# CONSTANTS
# ============================================================================

DIV_INFO = [
    ('SP', 'Seed Production'),
    ('SM', 'Seed Marketing'),
    ('OF', 'Office'),
]

DEG_LIST = [
    ('PM', 'Production Manager'),
    ('AM', 'Admin Manager'),
    ('FM', 'Finance Manager'),
    ('MM', 'Marketing Manager'),
]

DEP_DIV = [
    ('SP', 'Seed Production'),
    ('SM', 'Seed Marketing'),
    ('OF', 'Office'),
]

STATUS_CHOICES = [
    ('ON', 'Active'),
    ('OFF', 'Inactive'),
]

EXAMINE_CHOICES = [
    ('Pending', 'Pending'),
    ('Re-Pending', 'Re-Pending'),
    ('Re-Pending-again', 'Re-Pending-again'),
    ('Approved', 'Approved'),
    ('Rejected', 'Rejected'),
]

CATEGORY_CHOICES = [
    ('COM', 'Company'),
    ('CG', 'Contract Growers'),
]

PAYMENT_STATUS = [
    ('pending', 'Pending'),
    ('paid', 'Paid'),
]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_upload_path(instance, filename, sub_path=''):
    """Generate upload path for images."""
    ext = filename.split('.')[-1]
    return os.path.join(sub_path, f"{instance.pk or 'temp'}.{ext}")


def compress_image(image_path, size=(600, 600), quality=70):
    """Compress image to reduce size."""
    if os.path.exists(image_path):
        img = Image.open(image_path)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.thumbnail(size)
        img.save(image_path, optimize=True, quality=quality)


# ============================================================================
# COMPANY MODEL
# ============================================================================

class Company(models.Model):
    """Company model with auto-generated com_id."""
    
    com_id = models.CharField(max_length=20, primary_key=True)
    cname = models.CharField(max_length=100, unique=True)
    
    def save(self, *args, **kwargs):
        if not self.com_id:
            cleaned_name = ''.join(e for e in self.cname if e.isalnum() or e.isspace())
            words = cleaned_name.split()
            initials = ''.join(word[0].upper() for word in words if word)
            self.com_id = initials[:5]
            
            original_com_id = self.com_id
            counter = 1
            while Company.objects.filter(com_id=self.com_id).exists():
                self.com_id = f"{original_com_id}_{counter}"
                counter += 1
        
        super().save(*args, **kwargs)

    def __str__(self):
        return self.com_id


# ============================================================================
# BUSINESS YEAR MODEL
# ============================================================================

class Byear(models.Model):
    """Business Year model with auto-status management."""
    
    byear = models.CharField(max_length=20, primary_key=True)
    current_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OFF')
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, blank=True, null=True)

    def save(self, *args, **kwargs):
        is_on = self.current_status == 'ON'
        
        with transaction.atomic():
            super().save(*args, **kwargs)
            
            if is_on:
                Byear.objects.filter(com_id=self.com_id).exclude(pk=self.pk).update(current_status='OFF')
                UserProfile.objects.filter(com_id=self.com_id).update(byear=self)

    def __str__(self):
        return self.byear


# ============================================================================
# BLOCK NAME MODEL
# ============================================================================

class BlockName(models.Model):
    """Block/Location model."""
    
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
        return self.b_id


# ============================================================================
# EMPLOYEE INFO MODEL
# ============================================================================

@deconstructible
class EmployeePhotoPath:
    """Generate employee photo upload path."""
    
    def __init__(self, sub_path='employee_photos/'):
        self.sub_path = sub_path
    
    def __call__(self, instance, filename):
        ext = filename.split('.')[-1]
        return os.path.join(self.sub_path, f"{instance.em_Id}.{ext}")


class Employee_Info(models.Model):
    """Employee information model."""
    
    em_Id = models.CharField(max_length=10, primary_key=True)
    em_Name = models.CharField(max_length=40)
    em_Mobile = models.CharField(max_length=14)
    em_Salary = models.CharField(max_length=10, blank=True, null=True)
    em_Email = models.EmailField(max_length=40, blank=True, null=True)
    em_Birth_Date = models.DateField(null=True, blank=True)
    em_Join_Date = models.DateField(null=True, blank=True)
    em_Desin = models.CharField(max_length=20, choices=DEG_LIST, default='PM')
    em_Dept = models.CharField(max_length=20, null=True, blank=True, choices=DEP_DIV, default='SP')
    em_photo = models.ImageField(upload_to=EmployeePhotoPath(), null=True, blank=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE, db_column='com_id')

    def __str__(self):
        return f"{self.em_Id} - {self.em_Name}"

    @property
    def employee_name(self):
        return self.em_Name

    def save(self, *args, **kwargs):
        old = None
        if self.pk:
            old = Employee_Info.objects.filter(pk=self.pk).first()
        
        if old and old.em_photo and old.em_photo != self.em_photo:
            old.em_photo.delete(save=False)
        
        super().save(*args, **kwargs)
        
        if self.em_photo and os.path.exists(self.em_photo.path):
            compress_image(self.em_photo.path)


# ============================================================================
# PRIVACY SETTINGS MODEL
# ============================================================================

class PrivacySettings(models.Model):
    """User privacy settings."""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='privacy')
    show_email = models.BooleanField(default=True)
    show_mobile = models.BooleanField(default=True)
    show_profile = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Privacy Settings - {self.user.username}"


# ============================================================================
# USER PROFILE MODEL
# ============================================================================

class UserProfile(models.Model):
    """Extended user profile model."""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    login_emp = models.ForeignKey(Employee_Info, on_delete=models.SET_NULL, blank=True, null=True)
    blockid = models.ForeignKey(BlockName, on_delete=models.SET_NULL, blank=True, null=True)
    role_groups = models.ManyToManyField(RoleGroup, blank=True, related_name='user_profiles')
    byear = models.ForeignKey(Byear, on_delete=models.SET_NULL, null=True, blank=True)
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)
    com_id = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} Profile"

    def save(self, *args, **kwargs):
        if not self.user_id:
            raise ValidationError("User is required for UserProfile.")
        return super().save(*args, **kwargs)

    @property
    def profile_image_url(self):
        return self.profile_image.url if self.profile_image else '/static/images/default_profile.png'


# ============================================================================
# CATEGORY MODEL
# ============================================================================

class Category(models.Model):
    """Category model with auto-generated ID."""
    
    catagory_id = models.CharField(max_length=20, blank=True, null=True, verbose_name="Category ID")
    catagory = models.CharField(max_length=100, verbose_name="Category Name")
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")

    class Meta:
        db_table = 'category'
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ['catagory']
        unique_together = [['catagory', 'com_id']]
        indexes = [
            models.Index(fields=['catagory_id']),
            models.Index(fields=['catagory']),
            models.Index(fields=['com_id']),
        ]

    def save(self, *args, **kwargs):
        if self.catagory and not self.catagory_id:
            cleaned_name = re.sub(r'[^\w\s]', '', self.catagory)
            words = cleaned_name.split()
            initials = ''.join(word[0].upper() for word in words if word)
            
            if len(initials) < 2:
                initials = cleaned_name[:3].upper()
            
            self.catagory_id = f"{self.com_id}_{initials}" if self.com_id else initials
        
        if self.pk is None:
            original_id = self.catagory_id
            counter = 1
            while Category.objects.filter(catagory_id=self.catagory_id, com_id=self.com_id).exists():
                self.catagory_id = f"{original_id}_{counter}"
                counter += 1
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.catagory_id} - {self.catagory}"

    @property
    def display_name(self):
        return self.catagory

    @property
    def full_display(self):
        return f"{self.catagory_id} - {self.catagory}"


# ============================================================================
# LANDLORD MODEL
# ============================================================================

@deconstructible
class LLordPhotoPath:
    """Generate landlord photo upload path."""
    
    def __init__(self, sub_path='LLord_photo/'):
        self.sub_path = sub_path
    
    def __call__(self, instance, filename):
        ext = filename.split('.')[-1]
        return os.path.join(self.sub_path, f"{instance.LLordID}.{ext}")


class Landlord(models.Model):
    """Landlord/Person model."""
    
    LLordID = models.CharField(max_length=50, primary_key=True)
    b_id = models.ForeignKey(BlockName, on_delete=models.SET_NULL, blank=True, null=True)
    FName = models.CharField(max_length=100)
    LName = models.CharField(max_length=100, blank=True, null=True)
    Address = models.TextField(blank=True, null=True)
    LMobile = models.CharField(max_length=20, blank=True, null=True)
    photo = models.ImageField(upload_to=LLordPhotoPath(), blank=True, null=True)
    catagory = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='catagory_id',
        related_name='landlords'
    )
    status = models.CharField(max_length=20, default='ON', choices=STATUS_CHOICES)
    remarks = models.CharField(max_length=255, blank=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    class Meta:
        db_table = 'landlord'
        indexes = [
            models.Index(fields=['LLordID']),
            models.Index(fields=['com_id', 'catagory']),
        ]

    def save(self, *args, **kwargs):
        try:
            old = self.__class__.objects.get(pk=self.pk)
            if old.photo and old.photo != self.photo:
                old.photo.delete(save=False)
        except self.__class__.DoesNotExist:
            pass
        
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.photo:
            self.photo.delete(save=False)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.LName or self.FName} ({self.LLordID[-7:]})"


# ============================================================================
# HEAD & SUBHEAD MODELS
# ============================================================================

class Head(models.Model):
    """Head/Account head model."""
    
    id = models.AutoField(primary_key=True)
    h_code = models.CharField(max_length=50)
    h_name = models.CharField(max_length=200, unique=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='company_heads')

    class Meta:
        db_table = 'head'
        unique_together = ('h_name', 'com_id')
        indexes = [
            models.Index(fields=['h_code']),
            models.Index(fields=['com_id']),
        ]

    def __str__(self):
        return f"{self.h_code} - {self.h_name}"


class SubHead(models.Model):
    """Sub-head/Account sub-head model."""
    
    id = models.AutoField(primary_key=True)
    head_code = models.ForeignKey(Head, on_delete=models.CASCADE, related_name='subheads')
    sub_code = models.CharField(max_length=50)
    sub_name = models.CharField(max_length=200)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='company_subheads')

    class Meta:
        db_table = 'subhead'
        unique_together = ('head_code', 'sub_name', 'com_id')
        indexes = [
            models.Index(fields=['sub_code']),
            models.Index(fields=['head_code', 'com_id']),
        ]

    def __str__(self):
        return f"{self.sub_code} - {self.sub_name}"


# ============================================================================
# COMMON EXPENSE MODEL
# ============================================================================

class CommonExpense(models.Model):
    """Common expense model."""
    
    head = models.ForeignKey(Head, on_delete=models.CASCADE, null=True, blank=True)
    subhead = models.ForeignKey(SubHead, on_delete=models.CASCADE, null=True, blank=True)
    b_id = models.ForeignKey(BlockName, on_delete=models.CASCADE)
    expense_date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    remarks = models.CharField(max_length=255, blank=True)
    invoice_img = models.ImageField(upload_to='images/com_expense_invoice_images/', blank=True, null=True)
    status = models.CharField(max_length=20, default='ON', choices=STATUS_CHOICES)
    examine_status = models.CharField(max_length=20, default='Pending', choices=EXAMINE_CHOICES)
    emp_id = models.ForeignKey(Employee_Info, on_delete=models.CASCADE, null=True, blank=True)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)
    invoice_no = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        unique_together = ('head', 'subhead', 'b_id', 'expense_date', 'invoice_no')
        ordering = ['-expense_date']
        indexes = [
            models.Index(fields=['expense_date']),
            models.Index(fields=['byear', 'com_id']),
        ]

    def __str__(self):
        return f"{self.head} - {self.subhead} - {self.b_id}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        if self.invoice_img:
            ext = os.path.splitext(self.invoice_img.name)[1]
            new_name = f"images/com_expense_invoice_images/{self.id}{ext}"
            
            if self.invoice_img.name != new_name:
                old_path = self.invoice_img.path
                new_path = os.path.join(os.path.dirname(old_path), f"{self.id}{ext}")
                
                if os.path.exists(old_path):
                    os.rename(old_path, new_path)
                
                self.invoice_img.name = new_name
                super().save(update_fields=['invoice_img'])


# ============================================================================
# KNOWLEDGE MODEL
# ============================================================================

class Knowledge(models.Model):
    """Knowledge base for Q&A."""
    
    SOURCE_CHOICES = [
        ("AI", "AI"),
        ("DB", "Database"),
    ]
    
    question = models.CharField(max_length=300, unique=True)
    answer = models.TextField()
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="AI")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.question


# ============================================================================
# PRODUCT DELIVERY MODEL
# ============================================================================

class ComProductDelivery(models.Model):
    """Company product delivery model."""
    
    subhead = models.ForeignKey(SubHead, on_delete=models.CASCADE, null=True, blank=True, related_name="product_deliveries")
    landlord = models.ForeignKey(Landlord, on_delete=models.CASCADE, null=True, blank=True, related_name="product_deliveries")
    delivery_invoice_no = models.CharField(max_length=50, null=True, blank=True)
    delivery_date = models.DateField()
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    rate_product = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE, null=True, blank=True)
    remarks = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"Delivery {self.id} - {self.delivery_date}"

    def save(self, *args, **kwargs):
        self.amount = self.quantity * self.rate_product
        super().save(*args, **kwargs)


# ============================================================================
# BASIC OFFICE EXPENSE MODEL
# ============================================================================

class BasicExpanseOffice(models.Model):
    """Basic office expense model."""
    
    subhead = models.ForeignKey(SubHead, on_delete=models.CASCADE, null=True, blank=True, related_name="office_expenses")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    remarks = models.CharField(max_length=255, blank=True)
    emp_id = models.ForeignKey(Employee_Info, on_delete=models.CASCADE, null=True, blank=True)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.subhead} - {self.amount}"


# ============================================================================
# EMPLOYEE PERMISSION MODEL
# ============================================================================

class EmpPermition(models.Model):
    """Employee permission model."""
    
    employee_id = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='emp_permission')
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE, related_name='emp_permissions')
    start_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField()
    time_duration = models.DurationField(blank=True, null=True, editable=False)

    def save(self, *args, **kwargs):
        if self.end_time and self.start_time:
            self.time_duration = self.end_time - self.start_time
        else:
            self.time_duration = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee_id.login_emp.em_Name if self.employee_id.login_emp else 'Unknown'} | {self.start_time.strftime('%Y-%m-%d %H:%M')} → {self.end_time.strftime('%Y-%m-%d %H:%M')}"


# ============================================================================
# H VARIETY MODEL
# ============================================================================

class HVariety(models.Model):
    """Hybrid variety model."""
    
    variety_id = models.CharField(max_length=20, primary_key=True)
    variety_name = models.CharField(max_length=100)
    status_info = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ON')
    remarks = models.CharField(max_length=255, blank=True, null=True)
    company = models.ForeignKey(Company, on_delete=models.CASCADE)

    def __str__(self):
        return self.variety_name


# ============================================================================
# MRR MODEL
# ============================================================================

class MRR(models.Model):
    """Material Receipt Record model."""
    
    mrr_no = models.CharField(primary_key=True, max_length=50)
    mrr_date = models.DateField()
    seed_type = models.ForeignKey(HVariety, on_delete=models.CASCADE, null=True, blank=True)
    seed_purchase_rate = models.DecimalField(max_digits=12, decimal_places=2)
    seed_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_price = models.DecimalField(max_digits=14, decimal_places=2, default=0, editable=False)
    remarks = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.mrr_no

    def save(self, *args, **kwargs):
        self.total_price = (self.seed_quantity or 0) * (self.seed_purchase_rate or 0)
        super().save(*args, **kwargs)


# ============================================================================
# IMMEDIATE DUE BILL MODEL
# ============================================================================

class ImediateDueBill(models.Model):
    """Immediate due bill model."""
    
    entry_date = models.DateField(default=timezone.now)
    vendor = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='COM')
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    payable_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    note = models.TextField()

    class Meta:
        ordering = ['-entry_date']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['category']),
            models.Index(fields=['payable_date']),
        ]

    def __str__(self):
        return f"{self.vendor} - {self.amount}"


# ============================================================================
# VEHICLE VISIT MODEL (Commented)
# ============================================================================

# class VehicleVisit(models.Model):
#     CAR_CHOICES = [
#         ('car', 'Car'),
#         ('truck', 'Truck'),
#         ('private_car', 'Private Car'),
#     ]
#     
#     number_plate_image = models.ImageField(upload_to='number_plates/')
#     vehicle_type = models.CharField(choices=CAR_CHOICES, max_length=20)
#     visit_time = models.DateTimeField(auto_now_add=True)
#     fuel_amount = models.FloatField()


# account/models.py
from django.db import models
from django.utils import timezone


class DailyDriveReport(models.Model):
    id = models.AutoField(primary_key=True, verbose_name="আইডি", editable=False)  # Add editable=False
    drive_day = models.DateField(verbose_name="ড্রাইভের দিন", help_text="যে দিনে ড্রাইভ সম্পন্ন হয়েছে")
    deposited_amount = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0.00,
        verbose_name="জমা করা অর্থ",
        help_text="সেই দিন জমা করা মোট অর্থ"
    )
    drive_km = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="ড্রাইভ কিলোমিটার",
        help_text="মোট ড্রাইভ দূরত্ব (কিমি)"
    )
    fuel_LPG = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="এলপিজি জ্বালানি",
        help_text="এলপিজি জ্বালানির পরিমাণ (লিটার)"
    )
    fuel_petrol = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="পেট্রোল জ্বালানি",
        help_text="পেট্রোল জ্বালানির পরিমাণ (লিটার)"
    )
    motor_others = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="মোটর অন্যান্য খরচ",
        help_text="মোটরের অন্যান্য খরচ"
    )
    trol = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="ট্রুল খরচ",
        help_text="ট্রুল সম্পর্কিত খরচ"
    )
    tour_bill = models.DecimalField(
            max_digits=8, 
            decimal_places=2, 
            default=0.00,
            verbose_name="ট্যুর খরচ",
            help_text="ট্যুর সম্পর্কিত খরচ"
        )
    daily_allowances = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="দৈনিক ভাতা",
        help_text="দৈনিক ভাতার পরিমাণ"
    )
    driver_salary = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="চালকের বেতন",
        help_text="চালকের দৈনিক বেতন"
    )
    others = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        default=0.00,
        verbose_name="অন্যান্য খরচ",
        help_text="অন্যান্য খরচসমূহ"
    )
    
    byear = models.ForeignKey('account.Byear', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="ব্যবসায়িক বছর")
    entry_by = models.ForeignKey('account.UserProfile', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="এন্ট্রি করেছেন")
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, verbose_name="কোম্পানি")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="তৈরির তারিখ")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="আপডেটের তারিখ")
    
    @property
    def total_fuel(self):
        """মোট জ্বালানি খরচ"""
        return (self.fuel_LPG or 0) + (self.fuel_petrol or 0)
    
    @property
    def total_expenses(self):
        """মোট খরচ"""
        return (
            (self.fuel_LPG or 0) + (self.fuel_petrol or 0) + 
            (self.motor_others or 0) + (self.trol or 0) + (self.tour_bill or 0) +
            (self.daily_allowances or 0) + (self.driver_salary or 0) + 
            (self.others or 0)
        )
    
    @property
    def net_amount(self):
        """নিট পরিমাণ (জমা - খরচ)"""
        return (self.deposited_amount or 0) - self.total_expenses
    
    def __str__(self):
        return f"{self.drive_day} - {self.driver_salary} TK"
    
    class Meta:
        verbose_name = "দৈনিক ড্রাইভ রিপোর্ট"
        verbose_name_plural = "দৈনিক ড্রাইভ রিপোর্টসমূহ"
        ordering = ['-drive_day']