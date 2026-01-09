from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import ProductCompany

@admin.register(ProductCompany)
class ProductCompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'contract_person', 'contact_number', 'email')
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
