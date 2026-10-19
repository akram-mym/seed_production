from django.contrib import admin
from .models import Company, UserProfile,  Byear, BlockName, Category


class CompanyAdmin(admin.ModelAdmin):
    # Show all fields except reverse relations
    list_display = [
        field.name for field in Company._meta.get_fields()
        if not (field.many_to_many or field.one_to_many)
    ] 
admin.site.register(Company, CompanyAdmin)
# -------------------------------
# UserProfile Admin
# -------------------------------
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user','login_emp','blockid','byear','com_id', 'created_at')
    search_fields = ('user__username',)
    list_filter = ('created_at',)


  

# -------------------------------
# Byear Admin
# -------------------------------
@admin.register(Byear)
class ByearAdmin(admin.ModelAdmin):
    list_display = ('byear', 'com_id')
    search_fields = ('byear', 'com_id')

# -------------------------------
# BlockName Admin
# -------------------------------
@admin.register(BlockName)
class BlockNameAdmin(admin.ModelAdmin):
    list_display = ('b_name', 'b_id', 'b_land_Ac', 'PerDecimal', 'state', 'division', 'com_id')
    search_fields = ('b_name', 'b_id', 'com_id')
    list_filter = ('division', 'state')

# -------------------------------
# Category Admin
# -------------------------------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id','catagory', 'catagory_id', 'com_id')
    search_fields = ('catagory', 'catagory_id', 'com_id')


from django.contrib import admin
from .models import Employee_Info

@admin.register(Employee_Info)
class Employee_InfoAdmin(admin.ModelAdmin):
    list_display = (
        'em_Id', 'em_Name', 'em_Mobile', 'em_Email',
        'em_Salary', 'em_Desin', 'em_Dept', 'com_id', 'em_Birth_Date', 'em_Join_Date'
    )
    search_fields = ('em_Id', 'em_Name', 'em_Email', 'em_Dept', 'em_Desin')
    list_filter = ('em_Dept', 'em_Desin', 'com_id')
    ordering = ('em_Id',)


from django.contrib import admin
from .models import Landlord, Category

@admin.register(Landlord)
class LandlordAdmin(admin.ModelAdmin):
    list_display = (
        'LLordID',
        'b_id',
        'catagory',
        'LName',
        'FName',
        'LMobile',
        'Address',
        'status',
        'com_id',
    )
    list_filter = ('catagory', 'status', 'com_id')
    search_fields = ('LLordID', 'LName', 'FName', 'LMobile', 'b_id')
    ordering = ('LName',)
    readonly_fields = ('LLordID',)  # LLordID auto-generated, make it read-only in admin


from django.contrib import admin
from .models import DailyDriveReport

@admin.register(DailyDriveReport)
class DailyDriveReportAdmin(admin.ModelAdmin):
    list_display = ['id', 'drive_day', 'deposited_amount', 'driver_salary', 'net_amount']
    list_filter = ['drive_day']
    search_fields = ['drive_day']
    readonly_fields = ['total_fuel', 'total_expenses', 'net_amount']
    fieldsets = (
        ('প্রধান তথ্য', {
            'fields': ('drive_day', 'deposited_amount', 'drive_km')
        }),
        ('জ্বালানি খরচ', {
            'fields': ('fuel_LPG', 'fuel_petrol')
        }),
        ('অন্যান্য খরচ', {
            'fields': ('motor_others', 'trol', 'daily_allowances', 'driver_salary', 'others')
        }),
        ('গণনাকৃত তথ্য', {
            'fields': ('total_fuel', 'total_expenses', 'net_amount'),
            'classes': ('collapse',)
        }),
    )