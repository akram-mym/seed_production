from django.db import models, transaction
from django.utils import timezone
from account.models import Landlord, Company

def sbc_bill_image_upload_to(instance, filename):
    return f"sbc_bill_images/{instance.bill_no}/{filename}"

class SBCBill(models.Model):
    bill_no = models.CharField(max_length=50, primary_key=True)
    bill_date = models.DateField(default=timezone.now)  # ✅ auto

    cc_ID = models.ForeignKey(
        Landlord,
        limit_choices_to={'category_id': 8},
        on_delete=models.CASCADE
    )

    debt_bill = models.DecimalField(max_digits=18, decimal_places=2)
    credit_bill = models.DecimalField(max_digits=18, decimal_places=2)
    Descr = models.TextField(blank=True, null=True)

    entryperson = models.CharField(max_length=30)
    byear = models.CharField(max_length=20)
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
