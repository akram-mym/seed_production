import os

from django.db import models, transaction
from django.utils import timezone
from account.models import Byear, Employee_Info, Landlord, Company

def sbc_bill_image_upload_to(instance, filename):
    return f"sbc_bill_images/{instance.bill_no}/{filename}"

class SBCBill(models.Model):
    bill_no = models.CharField(max_length=50, primary_key=True)
    bill_date = models.DateField(default=timezone.now)  # ✅ auto
    cc_ID = models.ForeignKey(
        Landlord,
        limit_choices_to={'catagory_id':3},
        on_delete=models.CASCADE
    )
    debt_bill = models.DecimalField(max_digits=18, decimal_places=2,default=0)
    credit_bill = models.DecimalField(max_digits=18, decimal_places=2,default=0)
    Descr = models.TextField(blank=True, null=True)
    entryperson = models.ForeignKey(Employee_Info,on_delete=models.CASCADE,null=True,blank=True)    
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE,null=True,blank=True )
    rtime = models.DateTimeField(default=timezone.now)
    image = models.ImageField(upload_to=sbc_bill_image_upload_to)
    sms_status = models.CharField(max_length=20, default='No')
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)
    class Meta:
        db_table = "sbc_bill"

    def generate_bill_no(self):
        sfdate_str = self.rtime.strftime("%Y%m%d%H%M%S")
        last_bill = SBCBill.objects.filter(
            com_id=self.com_id, byear=self.byear
        ).select_for_update().order_by('-bill_no').first()

        last_count = 0
        if last_bill:
            try:
                last_count = int(last_bill.bill_no.split('-')[-1])
            except:
                pass

        return f"{self.com_id}-{self.byear}-{sfdate_str}-{last_count+1:04d}"

    def save(self, *args, **kwargs):
        if not self.bill_no:
            with transaction.atomic():
                self.bill_no = self.generate_bill_no()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.bill_no

import os
from django.db import models
from django.db.models import Max
from decimal import Decimal

def sbc_bill_rate_image_upload_to(instance, filename):
    """
    Save uploaded image with filename as bill_no.extension
    """
    ext = filename.split('.')[-1]
    filename = f"{instance.bill_no}.{ext}" if instance.bill_no else filename
    return os.path.join('images/SBCSeedRate_bill/', filename)


class SBCSeedRateBill(models.Model):
    
    SEED_CATE = [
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

    bill_no = models.CharField(
        max_length=50,
        primary_key=True
    )
    cc_ID = models.ForeignKey(
        Landlord,
        limit_choices_to={'catagory_id': 3},
        on_delete=models.CASCADE
    )
    seed_type = models.CharField(
        max_length=100,
        choices=SEED_CATE,
        null=True,
        blank=True
    )
    seed_amount = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0
    )
    seed_rate = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0
    )
    seed_bill = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0
    )
    entryperson = models.ForeignKey(
        Employee_Info,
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
    image = models.ImageField(
        upload_to=sbc_bill_rate_image_upload_to,
        blank=True,
        null=True
    )
    com_id = models.ForeignKey(
        Company,
        on_delete=models.CASCADE
    )
    # ======================================
    # ✅ SINGLE CLEAN SAVE METHOD
    # ======================================
    def save(self, *args, **kwargs):
        # -------------------------------
        # Auto Generate Bill Number
        # -------------------------------
        if not self.bill_no:
            last_bill = SBCSeedRateBill.objects.aggregate(
                Max('bill_no')
            )['bill_no__max']

            if last_bill:
                try:
                    last_num = int(last_bill.split('-')[-1])
                except:
                    last_num = 0
            else:
                last_num = 0

            new_num = last_num + 1

            year = str(self.byear) if self.byear else "0000"

            # safer company code/name
            company = (
                self.com_id.com_id
                if hasattr(self.com_id, 'com_id')
                else str(self.com_id)
            )
            self.bill_no = f"{company}-{year}-{new_num:04d}"

        # -------------------------------
        # Auto Calculate Seed Bill
        # -------------------------------
        self.seed_bill = (
            Decimal(self.seed_amount or 0) *
            Decimal(self.seed_rate or 0)
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.bill_no