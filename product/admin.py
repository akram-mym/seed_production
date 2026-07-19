import site

from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import ProductBill, ProductCompany, ProductReceived, ProductStock, CompanyReceivedInvoice

@admin.register(ProductCompany)
class ProductCompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'contract_person', 'contact_number', 'email','status','com_id')
    list_filter = ('name',)
    search_fields = ('name', 'contract_person', 'email', 'contact_number')
    list_per_page = 20
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'address')
        }),
        ('Contact Information', {
            'fields': ('contract_person', 'contact_number', 'email'),
            'classes': ('collapse',)
        }),
    )
    
from django.contrib import admin
from django.utils import timezone
from .models import CompanyDeliveryInvoice, Delivery


# ---------- Inline Delivery ----------
class DeliveryInline(admin.TabularInline):
    model = Delivery
    extra = 0
    fields = ('product', 'quantity', 'notes', 'created_at')
    readonly_fields = ('created_at',)


# ---------- CompanyDeliveryInvoice Admin ----------
@admin.register(CompanyDeliveryInvoice)
class CompanyDeliveryInvoiceAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'invoice_no',
        'person',
        'invoice_date',
        'delivery_by',
        'created_by',
        'created_at',
    )

    list_filter = (
        'person',
        'invoice_date',
        'created_at',
    )

    search_fields = (
        'invoice_no',
        'person__name',
        'delivery_by',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
        'created_by',
    )

    inlines = [DeliveryInline]

    date_hierarchy = 'invoice_date'

    ordering = ('-created_at',)

    def save_model(self, request, obj, form, change):
        """
        Automatically set created_by on first save
        """
        if not obj.pk:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(ProductStock)
class ProductStockAdmin(admin.ModelAdmin):
    list_display = ('product', 'com_id', 'opening_stock', 'received_stock', 'deliver_stock', 'closing_stock')
    list_filter = ('com_id',)
    search_fields = ('product__name',)
    list_per_page = 20
    
@admin.register(ProductReceived)
class ProductReceivedAdmin(admin.ModelAdmin):
    list_display = ('receive_date', 'invoice', 'product', 'product_quantity', 'product_unit_price', 'total_price', 'note', 'com_id')
    list_filter = ('receive_date', 'com_id')
    search_fields = ('invoice__invoice_no', 'product__name')
    list_per_page = 20

@admin.register(ProductBill)
class ProductBillAdmin(admin.ModelAdmin):
    list_display = ('bill_no','pc_code', 'sfdate', 'invoice', 'debt_bill', 'credit_bill', 'Descr', 'entryperson', 'byear', 'rtime', 'com_id')
    list_filter = ('sfdate', 'invoice', 'com_id')
    search_fields = ('bill_no', 'invoice__invoice_no', 'entryperson__name')
    list_per_page = 20  # Set the number of items per page
    
@admin.register(CompanyReceivedInvoice)
class CompanyReceivedInvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_no', 'product_company', 'invoice_status', 'bill_type', 'invoice_date', 'created_by')
    list_filter = ('product_company', 'invoice_status', 'bill_type', 'invoice_date')
    search_fields = ('invoice_no', 'product_company__name', 'created_by')
    list_per_page = 20  # Set the number of items per page
  