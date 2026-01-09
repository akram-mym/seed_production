from django.contrib import admin

from seed_growers.models import CgBill

# Register your models here.
@admin.register(CgBill)
class CgBillAdmin(admin.ModelAdmin):
    list_display = [field.name for field in CgBill._meta.fields]

# Alternatively, to register without the decorator:
#admin.site.register(CgBill, CgBillAdmin)