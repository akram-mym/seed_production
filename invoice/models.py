from django.db import models
from seeddealer.models import SeedDealer,Product

# Create your models here.
choice_items = [
    ('SO', 'Seed Order'),
    ('SD', 'Seed Delivery'),
    ('MR', 'Money Receipt'),
    ('MI', 'Money Invoice'),
]

class InvoiceList(models.Model):
    issue_for = models.ForeignKey('account.Employee_Info', on_delete=models.CASCADE, blank=True, null=True)
    type_issue = models.CharField(max_length=50, choices=choice_items, blank=True, null=True) 
    invoice_no = models.CharField(max_length=50, blank=True, null=True)
    top = models.CharField(max_length=20, default=1)
    status = models.CharField(max_length=20, default='ON')
    created_at = models.DateTimeField(auto_now_add=True)  # auto timestamp
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='invoice_lists')

    class Meta:
        db_table = 'invoice_list'
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoices'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.invoice_no} - {self.type_issue}"

class InvoiceItem(models.Model):
    invoice = models.ForeignKey(InvoiceList, on_delete=models.CASCADE, related_name='items')
    seeddealer = models.ForeignKey(SeedDealer,on_delete=models.CASCADE,related_name='invoice_seeddealers')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True)

    def save(self, *args, **kwargs):
        # automatically calculate total price
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    