from multiprocessing.heap import Heap
import os
from django import forms
from PIL import Image
from urllib import request
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from permissions.models import RoleGroup
from .models import BasicExpanseOffice, BlockName, Byear, Company,  Head,CommonExpense
from .models import UserProfile,  Employee_Info

from django import forms
#==================
# Base form 
#=======================
class ComIDModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        self.com_id = (
            getattr(getattr(self.user, "profile", None), "com_id", None)
            if self.user and self.user.is_authenticated
            else None
        )

        # Edit এ old com_id protected
        if self.instance and self.instance.pk and getattr(self.instance, "com_id", None):
            self.com_id = self.instance.com_id

    def clean(self):
        cleaned_data = super().clean()
        if not self.com_id:
            raise forms.ValidationError("Company profile is missing.")
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.pk or not getattr(instance, "com_id", None):
            instance.com_id = self.com_id
        if commit:
            instance.save()
            if hasattr(self, "save_m2m"):
                self.save_m2m()
        return instance
    
 #===================
 # Special Company 
 
  
    
#===============
# Category forms
#===============
from .models import Category

class CategoryForm(ComIDModelForm):
    # Read-only field to show auto-generated ID
    auto_generated_id = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'readonly': 'readonly',
            'placeholder': 'Auto-generated'
        }),
        label="Auto-generated Category ID",
        help_text="This ID will be automatically generated from the category name"
    )
    
    class Meta:
        model = Category
        fields = ['catagory']
        widgets = {
            'catagory': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Office Supplies, Travel Expenses',
                'autocomplete': 'off'
            }),
        }
        exclude = ['com_id', 'created_at', 'updated_at']
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['catagory'].label = "Category Name"
        self.fields['catagory'].help_text = "Enter the category name. The ID will be generated automatically."
        
        # If editing existing category, show current ID
        if self.instance and self.instance.pk:
            self.fields['auto_generated_id'].initial = self.instance.catagory_id
    
    def save(self, commit=True):
        # Clean the category name
        catagory_name = self.cleaned_data.get('catagory', '').strip()
        self.instance.catagory = catagory_name
        
        # Auto-generate ID logic (same as in model)
        if catagory_name and not self.instance.catagory_id:
            import re
            cleaned_name = re.sub(r'[^\w\s]', '', catagory_name)
            words = cleaned_name.split()
            initials = ''.join(word[0].upper() for word in words if word)
            
            if len(initials) < 2:
                initials = cleaned_name[:3].upper()
            
            # Use com_id from ComIDModelForm
            if hasattr(self.instance, 'com_id') and self.instance.com_id:
                self.instance.catagory_id = f"{self.instance.com_id}_{initials}"
            else:
                self.instance.catagory_id = initials
        
        return super().save(commit)

# একই CategoryForm create/update দুটোতেই ব্যবহার করা যাবে
CategoryUpdateForm = CategoryForm

#================
# 



# -------------------------------
# Custom Registration Form
# -------------------------------
class CustomRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    address = forms.CharField(max_length=255, required=False)
    profile_image = forms.ImageField(required=False)
    login_emp_id = forms.ModelChoiceField(
        queryset=Employee_Info.objects.all(),
        required=False,
        label="Block Employee"
    )

    class Meta:
        model = User
        fields = [
            'username', 
            'email', 
            'password1', 
            'password2', 
            'phone', 
            'address', 
            'profile_image',
            'login_emp_id'
        ]


# -------------------------------
# BlockNameForm Form
# -------------------------------
from .models import BlockName

class BlockNameForm(ComIDModelForm):
    class Meta:
        model = BlockName
        fields = [
            'b_name','b_land_Ac','PerDecimal','b_des','bso_email','state',
            'rlpay_day','land_update','division','emailst'
        ]  # 'com_id' removed from fields
        widgets = {           
            'b_name': forms.TextInput(attrs={'class': 'form-control'}),
            'b_land_Ac': forms.NumberInput(attrs={'class': 'form-control'}),
            'PerDecimal': forms.NumberInput(attrs={'class': 'form-control'}),
            'b_des': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'bso_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'rlpay_day': forms.TextInput(attrs={'class': 'form-control'}),
            'land_update': forms.NumberInput(attrs={'class': 'form-control'}),
            'division': forms.Select(attrs={'class': 'form-control'}),
            'emailst': forms.EmailInput(attrs={'class': 'form-control'}),
        }


# -------------------------------
# ByearForm
# -------------------------------

from .models import Byear

class ByearForm(ComIDModelForm):
    class Meta:
        model = Byear
        fields = ['byear', 'current_status']  # 'com_id' removed
        
        widgets = {
            'byear': forms.TextInput(attrs={'class': 'form-control','placeholder': 'eg. 2021-22'}),
            'current_status': forms.Select(attrs={'class': 'form-control'}),
        }


#========================
# employeeee Enrty Form
#========================
class EmployeeInfoForm(ComIDModelForm):
    class Meta:
        model = Employee_Info
        fields = [
            'em_Name', 'em_Mobile', 'em_Salary', 'em_Email',
            'em_Birth_Date', 'em_Join_Date',
            'em_Desin', 'em_Dept', 'em_photo'
        ]
        widgets = {
            'em_Name': forms.TextInput(attrs={'class': 'form-control'}),
            'em_Mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'em_Salary': forms.TextInput(attrs={'class': 'form-control'}),
            'em_Email': forms.EmailInput(attrs={'class': 'form-control'}),
            'em_Birth_Date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'em_Join_Date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'em_Desin': forms.TextInput(attrs={'class': 'form-control'}),
            'em_Dept': forms.TextInput(attrs={'class': 'form-control'}),
            'em_photo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        instance = super().save(commit=False)

        if self.user and not instance.com_id:
            instance.com_id = self.user.profile.com_id

        if commit:
            instance.save()
        return instance

        
        

# account/forms.py

from django import forms
from django.contrib.auth.models import User
from .models import UserProfile, Employee_Info



from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class UserForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        min_length=8
    )
    password2 = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        min_length=8
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name','is_staff']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'is_staff': forms.CheckboxInput(attrs={'class': 'form-check-input', 'checked': 'checked'})
        }
    
    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords do not match")
        
        return password2
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user

from django import forms
from django.contrib.auth.models import Group
from .models import UserProfile
from .models import Employee_Info


from django import forms
from django.core.exceptions import ValidationError
from .models import UserProfile, RoleGroup, Employee_Info

from django import forms
from django.core.exceptions import ValidationError
from .models import UserProfile, RoleGroup, Employee_Info

class UserProfileForm(forms.ModelForm):
    # Define role_groups as ModelMultipleChoiceField
    role_groups = forms.ModelMultipleChoiceField(
        queryset=RoleGroup.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Role Groups",
        help_text="Select one or more role groups"
    )
    
    class Meta:
        model = UserProfile
        exclude = ['com_id', 'user']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Update queryset for role_groups
        self.fields['role_groups'].queryset = RoleGroup.objects.filter(is_active=True)
        self.fields['role_groups'].widget = forms.CheckboxSelectMultiple()
        self.fields['role_groups'].required = False
        self.fields['role_groups'].label = "Role Groups"
        self.fields['role_groups'].widget.attrs.update({
            'class': 'form-check-input'
        })

        # Bootstrap CSS for other fields
        for field_name, field in self.fields.items():
            if field_name == 'role_groups':
                continue
            else:
                field.widget.attrs.update({'class': 'form-select'})

        # Login Employee
        used_emp_ids = UserProfile.objects.exclude(login_emp=None)

        if self.instance.pk:
            used_emp_ids = used_emp_ids.exclude(pk=self.instance.pk)

        used_emp_ids = used_emp_ids.values_list('login_emp_id', flat=True)

        self.fields['login_emp'].queryset = Employee_Info.objects.exclude(
            em_Id__in=used_emp_ids
        )
        self.fields['login_emp'].label = "Login Employee"
        self.fields['login_emp'].empty_label = "Select Employee"
        self.fields['login_emp'].label_from_instance = (
            lambda obj: f"{obj.em_Id} - {obj.employee_name}"
        )

        # Block
        self.fields['blockid'].label = "Block Name"
        self.fields['blockid'].empty_label = "Select Block"
        self.fields['blockid'].label_from_instance = (
            lambda obj: f"{obj.b_id} - {obj.b_name}"
        )

        # Other Labels
        self.fields['byear'].label = "Business Year"

    def clean_role_groups(self):
        """Custom validation for role_groups"""
        role_groups = self.cleaned_data.get('role_groups')
        
        # Allow empty selection
        if not role_groups:
            return RoleGroup.objects.none()
        
        return role_groups

    def save(self, commit=True):
        """Override save to handle many-to-many relationship properly"""
        instance = super().save(commit=False)
        
        if commit:
            instance.save()
            # Handle many-to-many relationship
            if hasattr(self, 'cleaned_data') and 'role_groups' in self.cleaned_data:
                role_groups = self.cleaned_data['role_groups']
                if role_groups is not None:
                    if role_groups:
                        # Set the selected role groups
                        instance.role_groups.set(role_groups)
                        print(f"Role groups saved: {list(role_groups)}")
                    else:
                        # Clear all if empty queryset
                        instance.role_groups.clear()
                        print("Role groups cleared (empty)")
                else:
                    # Clear all if None
                    instance.role_groups.clear()
                    print("Role groups cleared (None)")
        
        return instance
    
    


from django import forms
from django.contrib.auth.models import User
from .models import UserProfile

# forms.py
from django import forms
from django.contrib.auth.models import User
from .models import UserProfile

class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
           
        }

class UserProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['login_emp', 'blockid', 'role_groups','byear']
        widgets = {
            'app_page': forms.TextInput(attrs={'class': 'form-control'}),
            'per_decimal': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'login_emp': forms.TextInput(attrs={  # Change to TextInput for read-only
                'class': 'form-control',
                
                
            }),
            
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Make login_emp field read-only and display current value
        if self.instance and self.instance.login_emp:
            # Display the employee info as a string (you might want to customize this)
            employee_info = str(self.instance.login_emp)
            self.fields['login_emp'].widget.attrs.update({
                'value': employee_info,
                'class': 'form-control bg-light',
                'readonly': True,
                'disabled': False,
            })
        
        # For other dropdown fields
        for field_name in ['login_emp','blockid', 'byear']:
            self.fields[field_name].widget.attrs.update({'class': 'form-select'})
        
        # Optionally, you can also hide the field completely if needed
        # self.fields.pop('login_emp')


#======================
# Land lord form
#======================

from django import forms

from .models import Category, Landlord


class LandlordForm(ComIDModelForm):
    """Landlord (Grower) add/edit form — company-scoped category."""

    catagory = forms.ModelChoiceField(
        queryset=Category.objects.none(),          # safe default
        empty_label="— Select Category —",
        label="Category",
        required=True,
        error_messages={
            "required": "Category is required.",
            "invalid_choice": "Selected category is not valid for your company.",
        },
        widget=forms.Select(attrs={
            "class": "form-select",                # Bootstrap 5
            "id": "id_catagory",
        }),
    )

    class Meta:
        model = Landlord
        fields = [
            "catagory",
            "FName",
            "LName",
            "Address",
            "LMobile",
            "status",
            "photo",
        ]
        widgets = {
            "FName":   forms.TextInput(attrs={"class": "form-control"}),
            "LName":   forms.TextInput(attrs={"class": "form-control"}),
            "Address": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "LMobile": forms.TextInput(attrs={"class": "form-control"}),
            "status":  forms.Select(attrs={"class": "form-select"}),
            "photo":   forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)          # base sets self.com_id

        # ---- Category queryset scoped to current company ----
        if self.com_id:
            self.fields["catagory"].queryset = (
                Category.objects
                .filter(com_id=self.com_id)
                .order_by("catagory")              # ← field name যাচাই করুন
            )
        else:
            self.fields["catagory"].queryset = Category.objects.none()

        # ---- Label: "CAT001 - Residential" ----
        self.fields["catagory"].label_from_instance = (
            lambda obj: f"{obj.catagory_id} - {obj.catagory}"
        )

        # ---- Photo is optional ----
        self.fields["photo"].required = False

        # ---- Apply Bootstrap classes without overwriting form-select ----
        for name, field in self.fields.items():
            widget = field.widget
            current = widget.attrs.get("class", "")
            target = "form-select" if isinstance(widget, forms.Select) else "form-control"
            if target not in current.split():
                widget.attrs["class"] = f"{current} {target}".strip()

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if not photo:
            return photo

        # ---- Size limit: 3 MB ----
        if photo.size > 3 * 1024 * 1024:
            raise forms.ValidationError("Photo size must be under 3MB.")

        # ---- Type check: use content_type if present, else extension ----
        allowed_types = {
            "image/jpeg", "image/jpg", "image/pjpeg",
            "image/png", "image/x-png",
            "image/webp",
            "image/gif",
            "image/heic", "image/heif",          # iPhone photos
        }
        allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".heif"}

        ctype = (getattr(photo, "content_type", None) or "").lower()
        ext = os.path.splitext(getattr(photo, "name", ""))[1].lower()

        # Accept if EITHER the content-type is allowed OR the extension is allowed.
        if ctype not in allowed_types and ext not in allowed_exts:
            raise forms.ValidationError(
                "Photo must be a JPEG, PNG, WEBP, or GIF image."
            )
        return photo
    
    
#=============
# HeadForm 
#=============
from django import forms
from account.models import Head

class HeadForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        # user keyword বের করা, না থাকলে None
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # Optional: Filter queryset for ForeignKey
        if self.user:
            if 'com_id' in self.fields:
                self.fields['com_id'].queryset = Head.objects.filter(
                    com_id=self.user.userprofile.com_id
                )

    class Meta:
        model = Head
        fields = ['h_name']  # 'com_id' include only if needed
        widgets = {
           
            'h_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter head name'}),
        }




# account/forms.py
from django import forms
from account.models import SubHead

class SubHeadForm(forms.ModelForm):
    class Meta:
        model = SubHead
        fields = ['head_code',  'sub_name']  # remove com_id
        widgets = {
            'head_code': forms.Select(attrs={'class': 'form-select'}),           
            'sub_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Sub Head Name'}),
        }

    def __init__(self, *args, **kwargs):
        com_id = kwargs.pop('com_id', None)  # Company from logged-in user
        super().__init__(*args, **kwargs)
        if com_id:
            # Filter head dropdown to only this company
            self.fields['head_code'].queryset = self.fields['head_code'].queryset.filter(com_id=com_id)


from django import forms
from .models import CommonExpense
from django.forms.widgets import SelectDateWidget

class CommonExpenseForm(forms.ModelForm):
    class Meta:
        model = CommonExpense
        fields = ['head', 'subhead', 'b_id', 'expense_date', 'amount', 'remarks', 'invoice_img']
        widgets = {
            'head': forms.Select(attrs={'class':'form-control', 'id':'head'}),
            'subhead': forms.Select(attrs={'class':'form-control', 'id':'subhead'}),
            'b_id': forms.Select(attrs={'class':'form-control'}),
            'expense_date': forms.DateInput(attrs={'type':'date', 'class':'form-control'}),
            'amount': forms.NumberInput(attrs={'class':'form-control', 'placeholder':'Enter amount'}),
            'remarks': forms.Textarea(attrs={'class':'form-control', 'placeholder':'Enter remarks', 'rows':2}),            
            'invoice_img': forms.ClearableFileInput(attrs={'class':'form-control'}),
        }



from django import forms
from .models import ComProductDelivery

# for land lord catagory=4, for seed growers
class ComProductDeliveryForm(forms.ModelForm):
    delivery_date = forms.DateField(
        widget=forms.DateInput(attrs={
            "type": "date",
            "class": "form-control"
        })
    )

    class Meta:
        model = ComProductDelivery
        fields = [
            "subhead",
            "landlord",
            "delivery_invoice_no",
            "delivery_date",
            "quantity",
            "rate_product",
            "remarks",
        ]
        widgets = {
            "subhead": forms.Select(attrs={"class": "form-control"}),
            "landlord": forms.Select(attrs={"class": "form-control"}),
            "delivery_invoice_no": forms.TextInput(attrs={"class": "form-control"}),
                       
            "quantity": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01"
            }),
            "rate_product": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01"
            }),
            "remarks": forms.TextInput(attrs={"class": "form-control"}),
        }
    def clean(self):
        cleaned_data = super().clean()
        quantity = cleaned_data.get("quantity")
        rate = cleaned_data.get("rate_product")

        if quantity is not None and quantity <= 0:
            self.add_error("quantity", "Quantity must be greater than zero.")

        if rate is not None and rate <= 0:
            self.add_error("rate_product", "Rate must be greater than zero.")

        return cleaned_data
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        if user:
            self.fields["landlord"].queryset = Landlord.objects.filter(
                catagory_id=4,
                status='ON',
                com_id=user.profile.com_id
            )


# for land lord catagory=4, for seed growers
class ComProductDeliveryForAllForm(forms.ModelForm):
    delivery_date = forms.DateField(
        widget=forms.DateInput(attrs={
            "type": "date",
            "class": "form-control"
        })
    )

    class Meta:
        model = ComProductDelivery
        fields = [
            "subhead",
            "landlord",
            "delivery_invoice_no",
            "delivery_date",
            "quantity",
            "rate_product",
            "remarks",
        ]
        widgets = {
            "subhead": forms.Select(attrs={"class": "form-control"}),
            "landlord": forms.Select(attrs={"class": "form-control"}),
            "delivery_invoice_no": forms.TextInput(attrs={"class": "form-control"}),
                       
            "quantity": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01"
            }),
            "rate_product": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01"
            }),
            "remarks": forms.TextInput(attrs={"class": "form-control"}),
        }
    def clean(self):
        cleaned_data = super().clean()
        quantity = cleaned_data.get("quantity")
        rate = cleaned_data.get("rate_product")

        if quantity is not None and quantity <= 0:
            self.add_error("quantity", "Quantity must be greater than zero.")

        if rate is not None and rate <= 0:
            self.add_error("rate_product", "Rate must be greater than zero.")

        return cleaned_data
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        if user:
            self.fields["landlord"].queryset = Landlord.objects.filter(                
                status='ON',
                com_id=user.profile.com_id,)

from django import forms

class DeliveryFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        label="Search",
        widget=forms.TextInput(attrs={
            'placeholder': 'Search deliveries...',
            'class': 'form-control'
        })
    )
    
    start_date = forms.DateField(
        required=False,
        label="From Date",
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        })
    )
    
    end_date = forms.DateField(
        required=False,
        label="To Date",
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        })
    )            

from django import forms
from .models import SubHead


class BasicExpanseOfficeForm(forms.Form):

    subhead = forms.ModelChoiceField(
        queryset=SubHead.objects.all(),
        required=False,
        empty_label="Select Sub Head"
    )

    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    remarks = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "Remarks"
        })
    )
    class Meta:
        model = BasicExpanseOffice
        fields = ['subhead', 'amount', 'remarks']

    widgets = {
    "subhead": forms.Select(attrs={"class": "form-select"}),
    "amount": forms.NumberInput(attrs={"class": "form-control"}),
    "remarks": forms.TextInput(attrs={"class": "form-control"}),
}


# from django import forms
# from .models import VehicleVisit

# class VehicleVisitForm(forms.ModelForm):
#     class Meta:
#         model = VehicleVisit
#         fields = ['number_plate_image', 'vehicle_type', 'fuel_amount']
        
        
# forms.py
from django import forms
from .models import HVariety

class HVarietyForm(forms.ModelForm):
    
    class Meta:
        model = HVariety
        fields = ['variety_id', 'variety_name']
        
        
from .models import MRR

class MRRForm(forms.ModelForm):
    
    class Meta:
        model = MRR

        fields = [
            'mrr_date',
            'seed_type',
            'seed_purchase_rate',
            'seed_quantity',
            'remarks'
        ]

        widgets = {
            'mrr_date': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}
            ),

            'seed_type': forms.Select(
                attrs={'class': 'form-control'}
            ),

            'seed_purchase_rate': forms.NumberInput(
                attrs={
                    'class': 'form-control form-control-sm',
                    'step': '0.01',
                    'placeholder': 'Enter Purchase Rate'
                }
            ),

            'seed_quantity': forms.NumberInput(
                attrs={
                    'class': 'form-control form-control-sm',
                    'step': '0.01',
                    'placeholder': 'Enter Quantity'
                }
            ),

            'remarks': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
        }
        
        
from django import forms
from .models import ImediateDueBill


class ImediateDueBillForm(forms.ModelForm):

    class Meta:
        model = ImediateDueBill

        fields = [
            'vendor',
            'category',
            'amount',
            'payable_date',
            'note',
        ]

        widgets = {
            'vendor': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Vendor Name',
                'required': 'required'
            }),

            'category': forms.Select(attrs={
                'class': 'form-select',
                'required': 'required'
            }),

            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Amount',
                'step': '0.01',
                'min': '0.01',
                'required': 'required'
            }),
            
            'payable_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': 'required'
            }),

            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional notes (optional)'
            }),
        }

        labels = {
            'vendor': 'Vendor Name',
            'category': 'Category',
            'amount': 'Amount ($)',
            'payable_date': 'Payable Date',
            'note': 'Note',
        }

    def clean_amount(self):
        """Validate amount is positive"""
        amount = self.cleaned_data.get('amount')
        if amount and amount <= 0:
            raise forms.ValidationError('Amount must be greater than zero.')
        return amount

    def clean_payable_date(self):
        """Validate payable date is not in the past (optional)"""
        from datetime import date
        payable_date = self.cleaned_data.get('payable_date')
        if payable_date and payable_date < date.today():
            raise forms.ValidationError('Payable date cannot be in the past.')
        return payable_date

    def clean(self):
        """Validate form fields together"""
        cleaned_data = super().clean()
        vendor = cleaned_data.get('vendor')
        amount = cleaned_data.get('amount')
        
        # Custom validation if needed
        if vendor and amount:
            # Example: Check if vendor name is too short
            if len(vendor) < 2:
                self.add_error('vendor', 'Vendor name must be at least 2 characters long.')
        
        return cleaned_data
        
class ImediateDueBillFormUpdate(forms.ModelForm):
    
    class Meta:
        model = ImediateDueBill

        fields = [
            
            'vendor',
            'category',
            'amount',
            'payable_date',
            'status',            
            'note',
        ]

        widgets = {

            'vendor': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Vendor Name'
            }),


            'category': forms.Select(attrs={
                'class': 'form-select'
            }),


            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Amount',
                'step': '0.01'
            }),
            
            'payable_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            
            'status' : forms.Select(attrs={
                'class': 'form-select'
            }),


            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Note'
            }),

        }     
        

# User Info ...........

from django import forms
from django.contrib.auth.models import User

class UserCreateForm(forms.ModelForm):
    """নতুন ইউজার তৈরির ফর্ম"""
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label='Password',
        min_length=8,
        help_text='Password must be at least 8 characters.'
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label='Confirm Password'
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'is_superuser']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'is_staff': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_superuser': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match!")
        return cleaned_data
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Username already exists!")
        return username
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists!")
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class UserUpdateForm1(forms.ModelForm):
    """ইউজার আপডেট ফর্ম"""
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label='New Password',
        required=False,
        help_text='Leave blank to keep current password.'
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label='Confirm New Password',
        required=False
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'is_superuser']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'is_staff': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_superuser': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match!")
        if password and len(password) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long!")
        return cleaned_data
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Username already exists!")
        return username
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Email already exists!")
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get('password'):
            user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user    



# reports/forms.py
from django import forms
from django.core.exceptions import ValidationError
from .models import DailyDriveReport
from datetime import date, datetime
import os


class DailyDriveReportForm(forms.ModelForm):
    """
    ফর্মটি DailyDriveReport মডেলের জন্য তৈরি করা হয়েছে
    """
    
    class Meta:
        model = DailyDriveReport
        fields = [
            'drive_day', 'deposited_amount', 'drive_km', 
            'fuel_LPG', 'fuel_petrol', 'motor_others', 
            'trol', 'tour_bill', 'daily_allowances', 'driver_salary', 'others'
        ]         
        exclude = ['com_id', 'byear', 'entry_by', 'created_at', 'updated_at']
        widgets = {
            'drive_day': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control',
                    'placeholder': 'ড্রাইভের দিন নির্বাচন করুন'
                }
            ),
            'deposited_amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ৫০০০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'drive_km': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ১৫০.৫০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'fuel_LPG': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ২০.৫০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'fuel_petrol': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ৩০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'motor_others': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ১০০০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'trol': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ৫০০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'tour_bill': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ১০০০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'daily_allowances': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ২০০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'driver_salary': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ১৫০০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
            'others': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'যেমন: ৩০০.০০',
                    'step': '0.01',
                    'min': '0'
                }
            ),
        }
        labels = {
            'drive_day': 'ড্রাইভের দিন',
            'deposited_amount': 'জমা করা অর্থ (টাকা)',
            'drive_km': 'ড্রাইভ কিলোমিটার (কিমি)',
            'fuel_LPG': 'এলপিজি জ্বালানি (লিটার)',
            'fuel_petrol': 'পেট্রোল জ্বালানি (লিটার)',
            'motor_others': 'মোটর অন্যান্য খরচ (টাকা)',
            'trol': 'ট্ল খরচ (টাকা)',
            'tour_bill': 'ভ্রমণ বিল (টাকা)',
            'daily_allowances': 'দৈনিক ভাতা (টাকা)',
            'driver_salary': 'চালকের বেতন (টাকা)',
            'others': 'অন্যান্য খরচ (টাকা)',
        }
        help_texts = {
            'drive_day': 'যে দিনে ড্রাইভ সম্পন্ন হয়েছে',
            'deposited_amount': 'সেই দিন জমা করা মোট অর্থ',
            'drive_km': 'মোট ড্রাইভ দূরত্ব',
            'fuel_LPG': 'এলপিজি জ্বালানির পরিমাণ',
            'fuel_petrol': 'পেট্রোল জ্বালানির পরিমাণ',
            'motor_others': 'মোটরের অন্যান্য খরচ',
            'trol': 'ট্রল সম্পর্কিত খরচ',
            'tour_bill': 'ভ্রমণ সংক্রান্ত বিল',
            'daily_allowances': 'দৈনিক ভাতার পরিমাণ',
            'driver_salary': 'চালকের দৈনিক বেতন',
            'others': 'অন্যান্য খরচসমূহ',
        }
        error_messages = {
            'drive_day': {
                'required': 'ড্রাইভের দিন উল্লেখ করা আবশ্যক',
                'invalid': 'সঠিক তারিখ দিন',
            },
            'deposited_amount': {
                'required': 'জমা করা অর্থ উল্লেখ করা আবশ্যক',
                'invalid': 'সঠিক সংখ্যা দিন',
                'min_value': 'ঋণাত্মক মান হতে পারে না',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add CSS classes to all fields
        for field_name, field in self.fields.items():
            if not isinstance(field.widget, forms.DateInput):
                if 'class' in field.widget.attrs:
                    field.widget.attrs['class'] += ' form-control'
                else:
                    field.widget.attrs['class'] = 'form-control'

    def clean(self):
        """
        ফর্ম ডেটা ভ্যালিডেশন
        """
        cleaned_data = super().clean()
        
        # Get all fields
        deposited_amount = cleaned_data.get('deposited_amount')
        fuel_LPG = cleaned_data.get('fuel_LPG')
        fuel_petrol = cleaned_data.get('fuel_petrol')
        motor_others = cleaned_data.get('motor_others')
        trol = cleaned_data.get('trol')
        tour_bill = cleaned_data.get('tour_bill')
        daily_allowances = cleaned_data.get('daily_allowances')
        driver_salary = cleaned_data.get('driver_salary')
        others = cleaned_data.get('others')
        
        # Check if at least one fuel type is provided
        if (fuel_LPG is None or fuel_LPG == 0) and (fuel_petrol is None or fuel_petrol == 0):
            raise ValidationError(
                'কমপক্ষে একটি জ্বালানি (এলপিজি অথবা পেট্রোল) উল্লেখ করতে হবে।',
                code='no_fuel'
            )
        
        # Check if total expenses exceed deposited amount
        if all(value is not None for value in [
            deposited_amount, fuel_LPG, fuel_petrol, motor_others, 
            trol, daily_allowances, driver_salary, others
        ]):
            total_expenses = (
                (fuel_LPG or 0) + (fuel_petrol or 0) + (motor_others or 0) + 
                (trol or 0) + (tour_bill or 0) + (daily_allowances or 0) + (driver_salary or 0) + 
                (others or 0)
            )
            
            if total_expenses > deposited_amount:
                raise ValidationError(
                    f'মোট খরচ ({total_expenses:.2f} টাকা) জমা করা অর্থের চেয়ে বেশি ({deposited_amount:.2f} টাকা)',
                    code='expenses_exceed_deposit'
                )
        
        return cleaned_data

    def clean_drive_day(self):
        """
        ড্রাইভের দিন ভ্যালিডেশন (ভবিষ্যত তারিখ গ্রহণ না করা)
        """
        drive_day = self.cleaned_data.get('drive_day')
        if drive_day and drive_day > date.today():
            raise ValidationError(
                'ভবিষ্যতের তারিখ দেওয়া যাবে না।',
                code='future_date'
            )
        return drive_day

    def clean_deposited_amount(self):
        """
        জমা করা অর্থ ভ্যালিডেশন
        """
        amount = self.cleaned_data.get('deposited_amount')
        if amount and amount < 0:
            raise ValidationError(
                'জমা করা অর্থ ঋণাত্মক হতে পারে না।',
                code='negative_amount'
            )
        return amount


class DailyDriveReportSearchForm(forms.Form):
    """
    ড্রাইভ রিপোর্ট সার্চ ফর্ম
    """
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(
            attrs={
                'type': 'date',
                'class': 'form-control',
                'placeholder': 'শুরু তারিখ'
            }
        ),
        label='শুরু তারিখ'
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(
            attrs={
                'type': 'date',
                'class': 'form-control',
                'placeholder': 'শেষ তারিখ'
            }
        ),
        label='শেষ তারিখ'
    )
    min_amount = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'ন্যূনতম পরিমাণ',
                'step': '0.01'
            }
        ),
        label='ন্যূনতম জমা',
        min_value=0
    )
    max_amount = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'সর্বোচ্চ পরিমাণ',
                'step': '0.01'
            }
        ),
        label='সর্বোচ্চ জমা',
        min_value=0
    )

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        min_amount = cleaned_data.get('min_amount')
        max_amount = cleaned_data.get('max_amount')
        
        if start_date and end_date and start_date > end_date:
            raise ValidationError(
                'শুরু তারিখ শেষ তারিখের চেয়ে বড় হতে পারে না।',
                code='invalid_date_range'
            )
        
        if min_amount and max_amount and min_amount > max_amount:
            raise ValidationError(
                'ন্যূনতম পরিমাণ সর্বোচ্চ পরিমাণের চেয়ে বড় হতে পারে না।',
                code='invalid_amount_range'
            )
        
        return cleaned_data


class DailyDriveReportBulkUploadForm(forms.Form):
    """
    এক্সেল/সিএসভি ফাইলের মাধ্যমে বাল্ক আপলোড ফর্ম
    """
    file = forms.FileField(
        required=True,
        widget=forms.FileInput(
            attrs={
                'class': 'form-control',
                'accept': '.csv, .xlsx, .xls'
            }
        ),
        label='এক্সেল/সিএসভি ফাইল আপলোড করুন',
        help_text='শুধুমাত্র .csv, .xlsx, .xls ফাইল সমর্থিত'
    )
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # File size limit (e.g., 5MB)
            if file.size > 5 * 1024 * 1024:
                raise ValidationError(
                    'ফাইলের সাইজ ৫ এমবি-এর বেশি হতে পারে না।',
                    code='file_too_large'
                )
            
            # File extension check
            allowed_extensions = ['.csv', '.xlsx', '.xls']
            file_extension = os.path.splitext(file.name)[1].lower()
            if file_extension not in allowed_extensions:
                raise ValidationError(
                    f'শুধুমাত্র {", ".join(allowed_extensions)} ফাইল সমর্থিত।',
                    code='invalid_file_type'
                )
        return file           