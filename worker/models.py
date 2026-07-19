from django.db import models
from account.models import Landlord, Byear, Employee_Info,BlockName, Company
from django.utils import timezone
from django.core.validators import FileExtensionValidator
from django.conf import settings
import os


# Create your models here.
class Worker_Attendance(models.Model):   
    worker =  models.ForeignKey(
        Landlord,
        limit_choices_to={'category': 6},  # Only show Landlord with category=6
        on_delete=models.CASCADE,
        verbose_name="Landlord (Category 6)"
    )
    date = models.DateField()
    daily_salary = models.DecimalField(max_digits=5, decimal_places=2, default=400.00, null=True, blank=True)
    present = models.BooleanField(default=False)
    bill_status= models.CharField(max_length=20,null=True,blank=True)
    locked = models.BooleanField(default=False)
    
    entryperson = models.ForeignKey(Employee_Info,on_delete=models.CASCADE,null=True,blank=True)    
    byear = models.ForeignKey(Byear, on_delete=models.CASCADE,null=True,blank=True )
    rtime = models.DateTimeField(default=timezone.now)
    block = models.ForeignKey(BlockName, on_delete=models.CASCADE,null=True,blank=True)   
    
    sms_status = models.CharField(max_length=20, null=True, default='No')
    com_id = models.ForeignKey(Company, on_delete=models.CASCADE,null=True,blank=True)

    class Meta:
        db_table = "wattendance"
        unique_together = ('worker', 'date', 'block')
        
    def __str__(self):
        return f"{self.worker.LName} - {self.present}"    