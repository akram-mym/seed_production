from django.db import models

# Create your models here.
from django.db import models
from django.utils import timezone

class Investment(models.Model):
    invest_code = models.CharField(max_length=40, unique=True, blank=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    investment_date = models.DateField()
    note = models.TextField(blank=True, null=True)
    invest_receipt = models.FileField(upload_to='investments/', blank=True, null=True)
    entrier_by = models.CharField(max_length=100, blank=True, null=True)
    byear = models.ForeignKey('account.Byear', on_delete=models.CASCADE,blank=True, null=True, related_name='investments')
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='investments')

    def save(self, *args, **kwargs):
        if not self.invest_code:
            self.invest_code = f"INV_{timezone.now().strftime('%Y%m%d_%H%M%S')}"
        super().save(*args, **kwargs)

class Own_Investment(models.Model):
    invest_code = models.CharField(max_length=40, unique=True, blank=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    investment_date = models.DateField()
    note = models.TextField(blank=True, null=True)
    invest_receipt = models.FileField(upload_to='own_investments/', blank=True, null=True)
    entrier_by = models.CharField(max_length=100, blank=True, null=True)
    byear = models.ForeignKey('account.Byear', on_delete=models.CASCADE,blank=True, null=True, related_name='own_investments')
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='own_investments')

    def save(self, *args, **kwargs):
        if not self.invest_code:
            self.invest_code = f"INV_{timezone.now().strftime('%Y%m%d_%H%M%S')}"
        super().save(*args, **kwargs)



# Create your models here.
from django.db import models

class Balance(models.Model):
    total_invest = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_expense = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_income = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    byear = models.ForeignKey('account.Byear', on_delete=models.CASCADE,blank=True,null=True, related_name='balances')
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='balances')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['byear', 'com_id'],
                name='unique_balance_per_year_company'
            )
        ]

    @property
    def total_balance(self):
        return self.total_income - self.total_expense + self.total_invest



class Expense(models.Model):
    expense_for = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    description = models.TextField(blank=True, null=True)

    byear = models.ForeignKey('account.Byear', on_delete=models.CASCADE, related_name='expenses')
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, related_name='expenses')
    


class Income(models.Model):
    income_from = models.CharField(max_length=100)
    amount = models.DecimalField(decimal_places=2, max_digits=12)
    description = models.TextField(blank=True, null=True)

    byear = models.ForeignKey('account.Byear', on_delete=models.CASCADE, blank=True, null=True, related_name='incomes')
    com_id = models.ForeignKey('account.Company', on_delete=models.CASCADE, blank=True, null=True, related_name='incomes')
    
    