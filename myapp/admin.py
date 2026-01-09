from django.contrib import admin
from myapp.models import  Contact


# Register your models here.
# Contact Model 
class ContactAdmin(admin.ModelAdmin):
    # Dynamically get all field names of the model
    list_display = [field.name for field in Contact._meta.get_fields()]

# Register the model with the custom admin
admin.site.register(Contact, ContactAdmin)





