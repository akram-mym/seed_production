from django.db import models, transaction
from django.utils import timezone
import os

from account.models import Company, Landlord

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
    entryperson = models.CharField(max_length=30, blank=False)
    byear = models.CharField(max_length=20, blank=False)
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
