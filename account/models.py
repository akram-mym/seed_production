from django.utils import timezone
import os

from django.db import models
from django.contrib.auth.models import User



# Company model
class Company(models.Model):
    com_id = models.CharField(max_length=20, primary_key=True)
    cname = models.CharField(max_length=100, unique=True)
    
    def save(self, *args, **kwargs):
        if not self.com_id:
            # Generate com_id from cname initials
            cleaned_name = ''.join(e for e in self.cname if e.isalnum() or e.isspace())
            words = cleaned_name.split()
            initials = ''.join(word[0].upper() for word in words if word)
            self.com_id = initials[:5]  # Limit to first 5 characters of initials
            
            # Ensure com_id is unique
            original_com_id = self.com_id
            counter = 1
            while Company.objects.filter(com_id=self.com_id).exists():
                self.com_id = f"{original_com_id}_{counter}"
                counter += 1
        
        super().save(*args, **kwargs)

    def __str__(self):
        return self.com_id
# -------------------------------
# Byear Model
# -------------------------------
class Byear(models.Model):
    STATUS_CHOICES = [
        ('ON', 'ON'),
        ('OFF', 'OFF'),
    ]
    
    byear = models.CharField(max_length=20,primary_key=True)
    current_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OFF')
    com_id = models.ForeignKey('account.Company',on_delete=models.CASCADE,blank=True,null=True)

    def save(self, *args, **kwargs):
        if self.current_status == 'ON':
            # Deactivate other years for the same company
            Byear.objects.filter(com_id=self.com_id).exclude(pk=self.pk).update(current_status='OFF')
            
            # Auto-switch all users to this active year
            UserProfile.objects.filter(com_id=self.com_id).update(byear=self)
        
        super().save(*args, **kwargs)
    def __str__(self):
        return self.byear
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
        return f"{self.b_id}-{self.b_name}"
    
    


# -------------------------------
# employee_info
# -------------------------------
from django.db import models
from PIL import Image
import os
import os

def employee_photo_path(instance, filename):
    ext = filename.split('.')[-1]
    return f"employee_photos/{instance.em_Id}.{ext}"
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
 
class Employee_Info(models.Model):
    em_Id = models.CharField(max_length=10, primary_key=True)
    em_Name = models.CharField(max_length=40)
    em_Mobile = models.CharField(max_length=14)
    em_Salary = models.CharField(max_length=10, blank=True, null=True)
    em_Email = models.EmailField(max_length=40, blank=True, null=True)
    em_Birth_Date = models.DateField(null=True, blank=True)
    em_Join_Date = models.DateField(null=True, blank=True)
    em_Desin = models.CharField(max_length=20,choices=DEG_LIST, default='PM')
    em_Dept = models.CharField(max_length=20, null=True, blank=True, choices=DEP_DIV, default='SP')
    em_photo = models.ImageField(upload_to=employee_photo_path,null=True,blank=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE, db_column='com_id')

    def __str__(self):
        return f"{self.em_Id}"
    
    @property
    def employee_name(self):
        return f"{self.em_Name}" 

    def save(self, *args, **kwargs):
        old = None

        if self.pk:
            old = Employee_Info.objects.filter(pk=self.pk).first()

        if old and old.em_photo and old.em_photo != self.em_photo:
            old.em_photo.delete(save=False)

        super().save(*args, **kwargs)

        if self.em_photo and os.path.exists(self.em_photo.path):
            img = Image.open(self.em_photo.path)

            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")

            img.thumbnail((600, 600))
            img.save(self.em_photo.path, optimize=True, quality=70)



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
    login_emp = models.ForeignKey(Employee_Info,on_delete=models.SET_NULL,        
        blank=True,
        null=True          
    )
    blockid = models.ForeignKey(BlockName,on_delete=models.SET_NULL,        
        blank=True,
        null=True          
    )
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ("manager", 'Manager'),
        ("sales", 'Sales'),        
        ('seed_grower', 'Seed-growers'),        
    )
    role = models.CharField(
        max_length=30,
        default='sales',
        choices=ROLE_CHOICES
    )
    PAGE_CHOICES = (
    ('dashboard', 'Dashboard'),
    ('manager_home', 'Manager Page'),
    ('sales_home', 'Sales Page'),
    ('seed_growers_home', 'Seed-growers Page'))

    app_page = models.CharField(
        max_length=30,
        choices=PAGE_CHOICES,
        blank=True,
        null=True
    )
    byear = models.ForeignKey(
        Byear,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    per_decimal= models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    com_id = models.ForeignKey('account.Company', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # def __str__(self):
    #     return f"Profile of {self.user.username}"
    
    def save(self, *args, **kwargs):
        if not self.user_id:
            raise ValueError("User must be set before saving UserProfile")
        super().save(*args, **kwargs)

    def profile_image_url(self):
        """Returns safe URL for profile image."""
        if self.profile_image:
            return self.profile_image.url
        return '/static/images/default_profile.png'  # adjust as needed

    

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
    
    STATUS_CHOICES = [
        ('ON', 'ON'),
        ('OFF', 'OFF'),
    ]
    
    LLordID = models.CharField(max_length=50, primary_key=True)
    b_id = models.ForeignKey(BlockName, on_delete=models.SET_NULL, blank=True, null=True)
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

    status = models.CharField(max_length=20, default='ON', choices=STATUS_CHOICES)
    remarks = models.CharField(max_length=255, blank=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    class Meta:
        db_table = 'landlord'
        
    def save(self, *args, **kwargs):
        
        try:
            old = self.__class__.objects.get(pk=self.pk)
            if old.photo and old.photo != self.photo:
                old.photo.delete(save=False)
        except self.__class__.DoesNotExist:
             pass  # Object is new, no old file to delete

        super().save(*args, **kwargs)    

    def delete(self, *args, **kwargs):
        if self.photo:
            self.photo.delete(save=False)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.LName} ({self.LLordID[-7:]})"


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
    
from django.db import models

class CommonExpense(models.Model):
    STATUS_CHOICES = [
        ('ON', 'ON'),
        ('OFF', 'OFF'),
    ]
    EXAMINE_CHOICES = [
        ('Pending', 'Pending'),
        ('Re-Pending', 'Re-Pending'),
        ('Re-Pending-again', 'Re-Pending-again'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]
    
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
    invoice_no = models.CharField(max_length=50, blank=True, null=True)  # Optional invoice number

    class Meta:
        unique_together = ('head', 'subhead', 'b_id', 'expense_date', 'invoice_no')
        ordering = ['-expense_date']

    def __str__(self):
        return f"{self.head} - {self.subhead} - {self.b_id}"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.invoice_img:
            import os
            from django.core.files.storage import default_storage

            ext = os.path.splitext(self.invoice_img.name)[1]
            new_name = f"images/com_expense_invoice_images/{self.id}{ext}"

            if self.invoice_img.name != new_name:
                old_path = self.invoice_img.path
                new_path = os.path.join(os.path.dirname(old_path), f"{self.id}{ext}")

                if os.path.exists(old_path):
                    os.rename(old_path, new_path)

                self.invoice_img.name = new_name
                super().save(update_fields=['invoice_img'])
 
    

class Knowledge(models.Model):
    question = models.CharField(max_length=300, unique=True)
    answer = models.TextField()
    source = models.CharField(
        max_length=20,
        choices=[("AI", "AI"), ("DB", "Database")],
        default="AI"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.question
    


class ComProductDelivery(models.Model):
    subhead = models.ForeignKey(
        SubHead,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="product_deliveries"
    )
    landlord = models.ForeignKey(
        Landlord,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="product_deliveries"
    )
    delivery_invoice_no = models.CharField(max_length=50,null= True,  blank=True)
    delivery_date = models.DateField()
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    rate_product = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE,null=True, blank=True) 
    remarks = models.CharField(max_length=255, null= True,  blank=True)

    def __str__(self):
        return f"Delivery {self.id} - {self.delivery_date}"

    
    def save(self, *args, **kwargs):
        self.amount = self.quantity * self.rate_product
        super().save(*args, **kwargs)

    
class BasicExpanseOffice(models.Model):
    
    subhead = models.ForeignKey(
        SubHead,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="office_expenses"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    remarks = models.CharField(max_length=255, blank=True)    
    emp_id = models.ForeignKey(Employee_Info, on_delete=models.CASCADE, null=True, blank=True)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE) 
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)  
    
    def __str__(self):
        return f"{self.subhead} - {self.amount}"
    
    
    def save(self, *args, **kwargs):        
        super().save(*args, **kwargs) 
        
        
from django.db import models
from django.utils import timezone


#=================
# EmpPermition
#=================

from django.db import models
from django.utils import timezone


class EmpPermition(models.Model):
    employee_id = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='emp_permission')
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE, related_name='emp_permissions')
    start_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField()
    time_duration = models.DurationField(blank=True, null=True, editable=False)

    def save(self, *args, **kwargs):
        # Automatically calculate duration
        if self.end_time and self.start_time:
            self.time_duration = self.end_time - self.start_time
        else:
            self.time_duration = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee_id.login_emp.em_Name} | {self.start_time.strftime('%Y-%m-%d %H:%M')} → {self.end_time.strftime('%Y-%m-%d %H:%M')}"
    
    from django.db import models

# class VehicleVisit(models.Model):
#     CAR_CHOICES = [
#         ('car', 'Car'),
#         ('truck', 'Truck'),
#         ('private_car', 'Private Car'),
#     ]

#     number_plate_image = models.ImageField(upload_to='number_plates/')
#     vehicle_type = models.CharField(choices=CAR_CHOICES, max_length=20)
#     visit_time = models.DateTimeField(auto_now_add=True)
#     fuel_amount = models.FloatField()
    

class HVariety(models.Model):
    
    STATUS_CHOICES = [
        ('ON', 'Active'),
        ('OFF', 'Inactive'),
    ]

    variety_id = models.CharField(max_length=20, primary_key=True)
    variety_name = models.CharField(max_length=100)
    status_info = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ON'
    )
    remarks = models.CharField(max_length=255, blank=True, null=True)

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE
    )

    def __str__(self):
        return self.variety_name
    
class MRR(models.Model):
    mrr_no = models.CharField(primary_key=True, max_length=50)
    mrr_date = models.DateField()
    seed_type = models.ForeignKey(HVariety,on_delete=models.CASCADE,null=True, blank=True)    
    seed_purchase_rate = models.DecimalField(max_digits=12, decimal_places=2)    
    seed_quantity = models.DecimalField(max_digits=12,decimal_places=2,default=0)
    total_price = models.DecimalField(max_digits=14,decimal_places=2,default=0)
    remarks = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.mrr_no
    
    def save(self, *args, **kwargs):    
        self.total_price = (
            (self.seed_quantity or 0) *
            (self.seed_purchase_rate or 0)
        )

        super().save(*args, **kwargs)
        
        
from django.db import models

class ImediateDueBill(models.Model):
    STATUS_CHOICES = [
        ('COM', 'Company'),
        ('CG', 'Contract Growers'),
    ]
    STATUS_CHOICES1 = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
    ]
    entry_date =models.DateField(default=timezone.now)
    
    
    vendor = models.CharField(max_length=100)  # Fixed spelling
    category = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='COM'
    )
    amount = models.DecimalField(  # Renamed for clarity
        max_digits=14,
        decimal_places=2,
        default=0
    )
    
    payable_date = models.DateField(blank=True,null=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES1,
        default='pending'
        
    )
    note = models.TextField()

    def __str__(self):
        return self.vendor
    
    
    
    
    # def __str__(self):
    #     return self.          
