from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User

from account.models import Byear, Landlord

class MessageLog(models.Model):
    """Model to track all messages sent to landlords"""
    
    MESSAGE_TYPES = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('whatsapp', 'WhatsApp'),
    ]
    
    STATUS_CHOICES = [
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('pending', 'Pending'),
    ]
    
    landlord = models.ForeignKey(Landlord, on_delete=models.CASCADE, related_name='message_logs')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES)
    message_content = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField(blank=True, null=True)
    recipient_email = models.EmailField(blank=True, null=True)
    recipient_phone = models.CharField(max_length=20, blank=True, null=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        ordering = ['-sent_at']
        verbose_name = 'Message Log'
        verbose_name_plural = 'Message Logs'
    
    def __str__(self):
        return f"{self.message_type} to {self.landlord} - {self.status}"
    
class Landmeasure(models.Model):
    
    STATUS_CHOICES = [
        ('self', 'Self'),
        ('others', 'Others'),        
    ]    
    landlord = models.ForeignKey(Landlord, on_delete=models.CASCADE, related_name='land_measures')
    measure_date = models.DateField()
    plot_owner_id = models.CharField(max_length=100, choices=STATUS_CHOICES)
    plot_no = models.CharField(max_length=50, blank=True, null=True)
    length_1_m = models.DecimalField(max_digits=10, decimal_places=2)
    length_2_m = models.DecimalField(max_digits=10, decimal_places=2)
    wedth_1_m = models.DecimalField(max_digits=10, decimal_places=2)
    wedth_2_m = models.DecimalField(max_digits=10, decimal_places=2)
    area_acres = models.DecimalField(max_digits=10, decimal_places=4, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True, null=True)
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='land_measures')
        
    class Meta:
        ordering = ['-measure_date']
        verbose_name = 'Land Measure'
        verbose_name_plural = 'Land Measures'
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['landlord', 'plot_no','com_id'],
                name='unique_landlord_plot_no'
            )
        ]    
    def __str__(self):
        return f"Measure for {self.landlord} on {self.plot_no} - {self.measure_date}"
    
class LandOwnerBill(models.Model): 
    landlord = models.ForeignKey(Landlord, on_delete=models.CASCADE, related_name='bills_land_owner')
    bill_date = models.DateField()
    total_area_acres = models.DecimalField(max_digits=10, decimal_places=4)
    per_decimal_rate = models.DecimalField(max_digits=10, decimal_places=2)
    total_bill_amount = models.DecimalField(max_digits=15, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    due_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=False)
    updated_at = models.DateTimeField(auto_now=False)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE,related_name='land_bills_byear', blank=True, null=True)    
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, null=False, blank=False)
    
    class Meta:
        ordering = ['-bill_date']
        verbose_name = 'Land Owner Bill'
        verbose_name_plural = 'Land Owner Bills'
        
    def __str__(self):
        return f"Bill for {self.landlord} on {self.bill_date} - Total: {self.total_bill_amount}"   
    
class LandOwnerPayment(models.Model):
    Landlord = models.ForeignKey(Landlord, on_delete=models.CASCADE, related_name='payments_land_owner')
    land_area_decimal = models.DecimalField(max_digits=10, decimal_places=2)
    land_bill_tk = models.DecimalField(max_digits=10, decimal_places=2)
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE,related_name='land_payments_byear', blank=True, null=True)
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, null=True,blank=True)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['Landlord', 'byear'],
                name='unique_landlord_year_payment'
            )
        ]

    def __str__(self):
        return f"{self.Landlord} - {self.byear}"