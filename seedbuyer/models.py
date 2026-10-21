import os

from django.db import models, transaction
from django.utils import timezone
from account.models import Byear, Employee_Info, Landlord, Company

def sbc_bill_image_upload_to(instance, filename):
    return f"sbc_bill_images/{instance.bill_no}/{filename}"

class SBCBillCounter(models.Model):
    com_id = models.ForeignKey(
        Company,
        on_delete=models.CASCADE
    )
    byear = models.ForeignKey(
        Byear,
        on_delete=models.CASCADE
    )
    last_number = models.PositiveBigIntegerField(default=0)

    class Meta:
        db_table = "sbc_bill_counter"
        constraints = [
            models.UniqueConstraint(
                fields=["com_id", "byear"],
                name="uniq_sbc_counter_company_byear"
            )
        ]

    def __str__(self):
        return f"{self.com_id}-{self.byear}: {self.last_number}"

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

        """
        Must be called inside transaction.atomic().
        Allocates a sequential number per company and business year.
        """

        if not self.com_id_id or not self.byear_id:
            raise ValueError(
                "Company and Business Year are required "
                "to generate bill_no."
            )

        # Existing bills থেকে সর্বোচ্চ serial বের করা।
        # এটি পুরোনো বিলের serial থেকে নতুন sequence চালু করতে সাহায্য করে।
        existing_bill_numbers = SBCBill.objects.filter(
            com_id_id=self.com_id_id,
            byear_id=self.byear_id
        ).values_list("bill_no", flat=True)

        max_existing_number = 0

        for bill_no in existing_bill_numbers:
            try:
                number = int(bill_no.rsplit("-", 1)[-1])
                max_existing_number = max(
                    max_existing_number,
                    number
                )
            except (ValueError, AttributeError):
                continue

        # প্রথমবার counter তৈরি হলে পুরোনো serial থেকে শুরু করবে।
        counter, created = SBCBillCounter.objects.get_or_create(
            com_id_id=self.com_id_id,
            byear_id=self.byear_id,
            defaults={
                "last_number": max_existing_number
            }
        )

        # একই Company + Business Year-এর concurrent request serialize করবে।
        counter = (
            SBCBillCounter.objects
            .select_for_update()
            .get(pk=counter.pk)
        )

        # পুরোনো বিল থেকে counter পিছিয়ে থাকলে তা ঠিক করা।
        counter.last_number = max(
            counter.last_number,
            max_existing_number
        ) + 1

        counter.save(update_fields=["last_number"])

        sfdate_str = (self.rtime or timezone.now()).strftime(
            "%Y%m%d%H%M%S"
        )

        return (
            f"{self.com_id}-{self.byear}-"
            f"{sfdate_str}-{counter.last_number:04d}"
        )


    def save(self, *args, **kwargs):
        with transaction.atomic():
            if not self.bill_no:
                self.bill_no = self.generate_bill_no()

            super().save(*args, **kwargs)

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