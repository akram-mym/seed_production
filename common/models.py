from django.db import models

# Create your models here.
from django.db import models
from django.utils import timezone

class Invoice(models.Model):
    invoice_no = models.CharField(max_length=50, unique=True, verbose_name="Invoice Number")
    customer_name = models.CharField(max_length=200, verbose_name="Customer Name")
    customer_email = models.EmailField(blank=True, null=True)
    sfdate = models.DateField(default=timezone.now, verbose_name="Invoice Date")
    
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Optional notes
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Invoice {self.invoice_no} - {self.customer_name}"

    @property
    def due_amount(self):
        return self.total_amount - self.paid_amount
