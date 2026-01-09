import datetime
from django.db import models

from account.models import Company, Landlord
from common.models import Invoice

# Create your models here.
class ProductCompany(models.Model):
    STATUS_CHOICES = [
    ('ON', 'ON'),
    ('OFF', 'OFF'),
]
    name = models.CharField(max_length=255)
    address = models.TextField(blank=True, null=True)
    contract_person = models.CharField(max_length=255, blank=True, null=True)
    contact_number = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='ON', blank=True)
    com_id = models.ForeignKey(Company,on_delete=models.CASCADE,null=True,blank=True
)

    
    
    def __str__(self):
        return self.name

class Product(models.Model):
    type_choices = [
        (1, 'Fertilizers'),
        (2, 'Fungicides'),
        (3, 'Insecticides'),
        (4, 'Weedicides'),
        (5, 'Nematocides'),
        (6, 'Micronutrients'),
    ]
    STATUS_CHOICES = [
        ('ON', 'ON'),
        ('OFF', 'OFF'),
    ]
    product_code = models.CharField(max_length=100, unique=True)
    product_name = models.CharField(max_length=255)
    product_type = models.IntegerField(choices=type_choices, default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ON', blank=True)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    @property
    def product_type_code(self):
        # Directly return integer as string
        return str(self.product_type)

    def __str__(self):
        return f"{self.product_code} - {self.product_name} type {self.product_type}"


from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone

class ProductStock(models.Model):
    product = models.ForeignKey('product.Product', on_delete=models.CASCADE, related_name='stocks')
    opening_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    received_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deliver_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    closing_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='product_stocks')
    
    class Meta:
        unique_together = ['product', 'com_id']
        verbose_name = 'Product Stock'
        verbose_name_plural = 'Product Stocks'
    
    def __str__(self):
        return f"Stock for {self.product.product_name} - {self.company.name}"
    
    def clean(self):
        """Validate that closing stock is correct"""
        calculated_closing = self.opening_stock + self.received_stock - self.deliver_stock
        if self.closing_stock != calculated_closing:
            raise ValidationError(f'Closing stock should be {calculated_closing}, not {self.closing_stock}')
    
    def save(self, *args, **kwargs):
        # Auto-calculate closing stock before saving
        self.closing_stock = self.opening_stock + self.received_stock - self.deliver_stock
        super().save(*args, **kwargs)


class CompanyReceivedInvoice(models.Model):
    product_company = models.ForeignKey('product.ProductCompany', on_delete=models.CASCADE, related_name='received_invoices')    
    invoice_no = models.CharField(max_length=100, unique=True)
    invoice_date = models.DateField(default=timezone.now)
    received_by = models.CharField(max_length=255, blank=True, null=True)
    # com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE,  related_name='received_invoices')
    
    
    class Meta:
        verbose_name = 'Company Received Invoice'
        verbose_name_plural = 'Company Received Invoices'
        ordering = ['-invoice_date']
    
    def __str__(self):
        return f"Received Invoice: {self.invoice_no} - {self.product_company.name}"
    
    def clean(self):
        super().clean()

        if self.invoice_date:
            invoice_date = self.invoice_date

            # Convert datetime.datetime to date if necessary
            if isinstance(invoice_date, datetime.datetime):
                invoice_date = invoice_date.date()

            today = timezone.localdate()  # Always date object

            if invoice_date > today:
                raise ValidationError({
                    'invoice_date': "Invoice date cannot be in the future."
                })


from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Sum, F

class CompanyDeliveryInvoice(models.Model):
    person = models.ForeignKey(
        'account.Landlord',
        on_delete=models.CASCADE,
        limit_choices_to={'category_id': 3},
        related_name='delivery_invoices'
    )
    invoice_no = models.CharField(max_length=100, unique=True)
    invoice_date = models.DateField(default=timezone.now)
    delivery_by = models.CharField(max_length=255, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True,null=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_delivery_invoices'
    )
    
    class Meta:
        verbose_name = 'Company Delivery Invoice'
        verbose_name_plural = 'Company Delivery Invoices'
        ordering = ['-invoice_date', '-created_at']
    
    def __str__(self):
        return f"Delivery Invoice: {self.invoice_no}"
    
    def clean(self):
        if self.invoice_date > timezone.now().date():
            raise ValidationError('Invoice date cannot be in the future')
    
    @property
    def total_amount(self):
        total = self.items.aggregate(
            total=Sum(F('quantity') * F('unit_price'))
        )['total']
        return total or 0
    
    @property
    def item_count(self):
        return self.items.count()
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)




from django.core.exceptions import ValidationError
from django.db import models

class ProductDelivery(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)
    product_quantity = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_date = models.DateField()
    invoice = models.ForeignKey(CompanyDeliveryInvoice, on_delete=models.CASCADE)
    note = models.TextField(blank=True, null=True)

    def clean(self):
        # ✅ Basic model-level validation only
        if self.product_quantity is not None and self.product_quantity <= 0:
            raise ValidationError("Quantity must be greater than zero")

    def __str__(self):
        return f"{self.product} - {self.product_quantity}"


class ProductReceived(models.Model):
    receive_date = models.DateField(default=timezone.now)
    invoice = models.ForeignKey(CompanyReceivedInvoice, on_delete=models.CASCADE, related_name='product_receives')
    product = models.ForeignKey('product.Product', on_delete=models.CASCADE, related_name='receives')
    product_quantity = models.DecimalField(max_digits=10, decimal_places=2)
    note = models.TextField(blank=True, null=True)
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='product_receives')
    
    class Meta:
        verbose_name = 'Product Received'
        verbose_name_plural = 'Product Received'
        ordering = ['-receive_date']
    
    def __str__(self):
        return f"Received: {self.product.product_name} - {self.product_quantity}"
    
    def clean(self):
        # Validate product quantity is positive
        if self.product_quantity <= 0:
            raise ValidationError('Product quantity must be greater than 0')
    

from django.db import models
from django.conf import settings
from product.models import CompanyDeliveryInvoice, Product  # adjust import if needed


class Delivery(models.Model):
    invoice = models.ForeignKey(
        CompanyDeliveryInvoice,
        on_delete=models.CASCADE,
        related_name='deliveriesinvoice'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='productdeliveries'
    )

    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    notes = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Invoice #{self.invoice.id} - {self.product} ({self.quantity})"
   