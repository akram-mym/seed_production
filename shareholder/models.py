from django.db import models
from django.core.validators import MinValueValidator 

# Create your models here.
from django.db import models

class PrimaryShareInvest(models.Model):
    landlord = models.OneToOneField(
        'account.Landlord',on_delete=models.CASCADE,null=True,blank=True,related_name='primary_share_invest'
    )
    amount = models.DecimalField(max_digits=10,decimal_places=2,default=0)
    received_date = models.DateField(null=True,blank=True)    
    total_share_invest = models.DecimalField(max_digits=10,decimal_places=2,default=0)
    unuser_invest = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,default=0)
    description = models.CharField(max_length=100, null=True, blank=True )
    


    def __str__(self):
        landlord = self.landlord if self.landlord else "No landlord"
        unuser_invest = self. unuser_invest if self.unuser_invest else "0"
        # return f"{landlord} -Unuseded Investment:{unuser_invest}"
        return f"{landlord}"

    class Meta:
        verbose_name_plural = "Share Investments"
        db_table = "share_invest"
        ordering = ['landlord__FName']  # if Landlord has a name field
       
class BussinessShareInvest(models.Model):
    landlord = models.ForeignKey(PrimaryShareInvest,on_delete=models.CASCADE,null=True,blank=True)
    amount = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True)
    received_date = models.DateField(null=True,blank=True)
    payable_date = models.DateField(null=True,blank=True)
    rate = models.DecimalField(max_digits=5,decimal_places=2,null=True,blank=True)
    invest_duration = models.IntegerField(default=0,null=True,blank=True)  # Duration in months or years
    total_interest = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True)
    byear = models.ForeignKey('account.Byear',on_delete=models.CASCADE,null=True,blank=True)    
    note = models.CharField(max_length=100, null=True, blank=True) 
    
    def __str__(self):
        landlord = self.landlord if self.landlord else "No landlord"
        amount = self.amount if self.amount else "0"
        byear = self.byear if self.byear else "No byear"
        return f"{landlord} - {amount}-{byear}" 
    
    # rate_monthly = models.DecimalField(
    #     max_digits=10,
    #     decimal_places=2,
    #     validators=[MinValueValidator(0.01)]
    # )

    # class Meta:
    #     verbose_name_plural = "Business Share Investments"
    #     db_table = "business_share_invest"