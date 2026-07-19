from django.db import models

# Create your models here.
from django.db import models
from account.models import Company

class Bank(models.Model):
    bank_name = models.CharField(max_length=255, verbose_name="Bank Name")
    branch = models.CharField(max_length=255, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    router_no = models.CharField(max_length=255, blank=True, null=True)    
    bank_mobile = models.CharField(max_length=20, blank=True, null=True, verbose_name="Mobile Number")
    br_email = models.EmailField(blank=True, null=True, verbose_name="Branch Email")
    ac_title = models.CharField(max_length=255, verbose_name="Account Title")
    account_no = models.CharField(max_length=50, blank=True, null=True, verbose_name="Account No")
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE)

    class Meta:
        db_table = 'Bank'  # ডাটাবেসে table নাম ঠিক রাখবে
        verbose_name = "Bank"
        verbose_name_plural = "Banks"

    def __str__(self):
        return f"{self.bank_name} - {self.branch}"

class BankCheque(models.Model):
    bank = models.ForeignKey(Bank, on_delete=models.CASCADE)
    prefix = models.CharField(max_length=20)
    cheque_no = models.CharField(max_length=50, unique=True)
    created_by = models.ForeignKey('account.UserProfile', on_delete=models.CASCADE,null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    
    

    def __str__(self):
        return self.cheque_no
    
    
from django.db import models
from django.utils import timezone

class Cheque(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('used', 'Used'),
        ('cancelled', 'Cancelled'),
        ('pending', 'Pending'),
    ]
    
    cheque_number = models.CharField(max_length=50, unique=True)
    bank = models.ForeignKey(Bank, on_delete=models.CASCADE, related_name='cheques', null=True, blank=True)
    
    # Issue details
    issue_date = models.DateField(null=True, blank=True)
    issued_to = models.CharField(max_length=255, blank=True, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    used_date = models.DateField(null=True, blank=True)
    
    # Additional info
    notes = models.TextField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey('account.UserProfile', on_delete=models.SET_NULL, null=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['cheque_number']),
            models.Index(fields=['status']),
            models.Index(fields=['bank', 'status']),
        ]
    
    def __str__(self):
        return f"{self.cheque_number} - {self.bank.bank_name}"
    
    def save(self, *args, **kwargs):
        # Auto-set used_date when status changes to used
        if self.status == 'used' and not self.used_date:
            self.used_date = timezone.now().date()
        super().save(*args, **kwargs)    
        
        
from django.db import models


class Transaction(models.Model):

    TRANSACTION_TYPES = (
        ('credit', 'Credit'),
        ('withdraw', 'Withdraw'),
    )

    bank = models.ForeignKey(
        'Bank',
        on_delete=models.CASCADE,
        related_name='transactions'
    )
    cheque_number = models.CharField(
        max_length=255,
        null=True, blank=True,
        
    )

    type = models.CharField(
        max_length=10,
        choices=TRANSACTION_TYPES
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    description = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    reference_no = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    transaction_date = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-transaction_date']
        verbose_name = "Transaction"
        verbose_name_plural = "Transactions"

    def __str__(self):
        return f"{self.bank.bank_name} - {self.type} - {self.amount}"        