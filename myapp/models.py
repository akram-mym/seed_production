from django.db.models import CASCADE
from django.db import models

from account.models import Company

# Contact model
class Contact(models.Model):
    name = models.CharField(max_length=20)
    email = models.EmailField(max_length=40)
    des = models.TextField(max_length=100)

    def __str__(self):
        return self.name




    

# Employee model
COM_INFO = [
    ('01', 'SAF'),
    ('02', 'FFA'),
    ('03', 'SSA'),
]



# Hotel model
class Hotel(models.Model):
    name = models.CharField(max_length=50)
    hotel_Main_Img = models.ImageField(upload_to='images/')

    def __str__(self):
        return self.name


class Budget(models.Model):
    name = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='budgets', blank=True, null=True)
    period = models.CharField(max_length=50)  # e.g., 'Monthly', 'Quarterly', 'Yearly'
    start_date = models.DateField()
    end_date = models.DateField()
    
    def __str__(self):
        return f"{self.name} - ${self.amount}"
    
    