from django.db import models, transaction
from django.utils import timezone
import os

from account.models import Byear, Company, Employee_Info, Landlord

def cg_bill_image_upload_to(instance, filename):
    """
    Dynamically sets the upload path for bill images using the bill_no.
    """
    ext = filename.split('.')[-1]  # Get the file extension
    filename = f"{instance.bill_no}.{ext}"  # Name file after bill_no
    return os.path.join('images/cg_payment_bill/', filename)

class CgBill(models.Model):
    bill_no = models.CharField(max_length=50, primary_key=True, blank=False)
    sfdate = models.DateField(null=False, blank=False)
    cc_ID =  models.ForeignKey(
        Landlord,
        limit_choices_to={'category': 3},  # Only show Landlord with category=3
        on_delete=models.CASCADE,
        verbose_name="Landlord (Category 3)"
    )
    debt_bill = models.DecimalField(max_digits=18, decimal_places=2)
    credit_bill = models.DecimalField(max_digits=18, decimal_places=2)    
    Descr = models.TextField(null=True, blank=True)
    entryperson = models.ForeignKey(Employee_Info,on_delete=models.CASCADE,null=True,blank=True)    
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE,null=True,blank=True )
    rtime = models.DateTimeField(default=timezone.now)
    image = models.ImageField(upload_to=cg_bill_image_upload_to, null=False, blank=False)
    sms_status = models.CharField(max_length=20, null=True, default='No')
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    class Meta:
        db_table = "cgbill"

    def generate_bill_no(self):
        """
        Generates a unique bill number based on company, year, timestamp, and last count.
        """
        sfdate_str = self.rtime.strftime("%Y%m%d%H%M%S")
        last_bill = CgBill.objects.filter(com_id=self.com_id, byear=self.byear).select_for_update().order_by('-bill_no').first()
        if last_bill and last_bill.bill_no:
            try:
                last_count = int(last_bill.bill_no.split('-')[-1])
            except ValueError:
                last_count = 0
            total_count = last_count + 1
        else:
            total_count = 1
        return f"{self.com_id}-{self.byear}-{sfdate_str}-{total_count:04d}"

    def save(self, *args, **kwargs):
        """
        Overrides save() to ensure bill_no exists before saving, which is required for naming the image.
        """
        if not self.rtime:
            self.rtime = timezone.now()
        self.sfdate = self.rtime.date()
        if not self.bill_no:
            with transaction.atomic():
                self.bill_no = self.generate_bill_no()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.bill_no


from django.db import models
from account.models import Landlord  # Adjust import according to your project

class CGBank(models.Model):
    LLid = models.ForeignKey(
        Landlord,
        limit_choices_to={'category': 3},  # Only show Landlord with category=3
        on_delete=models.CASCADE,
        verbose_name="Landlord (Category 3)"
    )
    BankName = models.CharField(max_length=100)
    Branch = models.CharField(max_length=100, blank=True, null=True)
    RouterNo = models.CharField(max_length=50, blank=True, null=True)
    AcTitle = models.CharField(max_length=100)
    AcNo = models.CharField(max_length=50)

    class Meta:
        db_table = "CGBank"
        verbose_name = "CG Bank"
        verbose_name_plural = "CG Banks"

    def __str__(self):
        return f"{self.LLid} - {self.BankName} ({self.AcNo})"


class SeedProductionInfo(models.Model):
    SEED_CATE =[
        ('SAF1', 'SAF1'),
        ('SAF2', 'SAF2'),
        ('SAF3', 'SAF3'),
        ('SAF4', 'SAF4'),
        ('SAF5', 'SAF5'),
        ('SAF6', 'SAF6'),
        ('SAF7', 'SAF7'),
        ('SAF8', 'SAF8'),
        ('SAF9', 'SAF9'),
        ('Slender', 'Slender'),
        ('Others', 'Others'),        
    ]    
    person = models.ForeignKey(
        Landlord,
        limit_choices_to={'category': 3},  # Only show Landlord with category=3
        on_delete=models.CASCADE,
        verbose_name="Landlord (Category 3)"
    )
    land_acreage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    seed_type = models.CharField(max_length=100, null=True, blank=True, choices=SEED_CATE)    
    quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    seed_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_price=models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE,null=True,blank=True )
    remarks = models.TextField(null=True, blank=True)
    created_by = models.ForeignKey(Employee_Info, on_delete=models.SET_NULL, null=True, blank=True)
    

    class Meta:
        db_table = "seed_production"
        verbose_name = "Seed Production"
        verbose_name_plural = "Seed Productions"
        
    def save(self, *args, **kwargs):
    
        self.total_price = (
            (self.quantity or 0) *
            (self.seed_rate or 0)
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.person.LName
    
    
from django.db import models


class SeedSendToSPPC(models.Model):
    cg_id = models.ForeignKey(Landlord, on_delete=models.CASCADE, null=True, blank=True)  # Store Landlord ID as string
    block = models.CharField(max_length=255, blank=True, null=True)
    voucher_no = models.CharField(max_length=255, blank=True, null=True)
    picture_file = models.ImageField(
        upload_to='seed_send_to_sppc/',
        blank=True,
        null=True
    )
    send_date = models.DateField(blank=True, null=True)
    variety_name = models.CharField(max_length=255, blank=True, null=True)
    seed_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True
    )
    seed_moisture = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True
    )
    truck_no = models.CharField(max_length=100, blank=True, null=True)
    driver_mobile = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )
    receiver_company = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    destination = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    note = models.TextField(blank=True, null=True)
    com_id = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    byear = models.ForeignKey(
        Byear,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    entryperson = models.ForeignKey(
        Employee_Info,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    combined_code = models.CharField(max_length=50, blank=True, null=True)

    

    class Meta:
        db_table = 'seed_send_to_sppc'

    def __str__(self):
        return f"{self.voucher_no} - {self.variety_name}"  
    
    def save(self, *args, **kwargs):
        if self.com_id and self.voucher_no:
            com = self.com_id.com_id if hasattr(self.com_id, 'com_id') else str(self.com_id)
            self.combined_code = f"{com}_{self.voucher_no}"
            super().save(*args, **kwargs)  