from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Seedbed

@admin.register(Seedbed)
class SeedbedAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'cc_name', 'hybrid_variety', 'land', 'parent',
        'soaking_date', 'incubation_date', 'setting_date',
        'dry_seed_kg', 'wet_seed_kg', 'per_dimal_seed_kg',
        'seed_area', 'dy', 'com_id'
    )
    list_filter = ('com_id', 'hybrid_variety', 'soaking_date', 'incubation_date')
    search_fields = ('cc_name', 'hybrid_variety', 'parent', 'dy')
    ordering = ('-id',)
    list_per_page = 25
