from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Invoice

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_no', 'customer_name', 'sfdate', 'total_amount', 'paid_amount', 'due_amount')
    search_fields = ('invoice_no', 'customer_name')
    list_filter = ('sfdate',)