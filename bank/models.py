from django.db import models

# Create your models here.
from django.db import models
from account.models import Company

class Bank(models.Model):
    bank_name = models.CharField(max_length=255, verbose_name="Bank Name")
    branch = models.CharField(max_length=255, blank=True, null=True)
    router_no = models.CharField(max_length=255, blank=True, null=True)    
    bank_mobile = models.CharField(max_length=20, blank=True, null=True, verbose_name="Mobile Number")
    ac_title = models.CharField(max_length=255, verbose_name="Account Title")
    account_no = models.CharField(max_length=50, blank=True, null=True, verbose_name="Account No")
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    class Meta:
        db_table = 'Bank'  # ডাটাবেসে table নাম ঠিক রাখবে
        verbose_name = "Bank"
        verbose_name_plural = "Banks"

    def __str__(self):
        return f"{self.bank_name} - {self.branch}"
