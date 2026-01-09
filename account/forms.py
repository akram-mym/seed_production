from multiprocessing.heap import Heap
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import BlockName, Byear,  Head
from .models import UserProfile,  Employee_Info

from django import forms
#==================
# Base form 
#=======================
class ComIDModelForm(forms.ModelForm):
    """
    Base ModelForm that automatically sets com_id from logged-in user.
    All forms inheriting from this should pass `user=request.user` on init.
    """
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        if self.user:
            cleaned_data['com_id'] = self.user.profile.com_id
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.com_id = self.cleaned_data.get('com_id')
        if commit:
            instance.save()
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
        fields = ['byear']  # 'com_id' removed
        widgets = {
            'byear': forms.TextInput(attrs={'class': 'form-control','placeholder': 'eg. 2021-22'}),
        }


#========================
# employeeee Enrty Form
#========================
class EmployeeInfoForm(ComIDModelForm):
    class Meta:
        model = Employee_Info
        fields = [            
            'em_Name','em_Mobile','em_Salary','em_Email','em_Birth_Date',
            'em_Join_Date','em_Desin','em_Dept'
        ]
        widgets = {           
            'em_Name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Employee Name'}),
            'em_Mobile': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Mobile Number'}),
            'em_Salary': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Salary'}),
            'em_Email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}),
            'em_Birth_Date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'em_Join_Date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'em_Desin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Designation'}),
            'em_Dept': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Department'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Assign company ID as string
        if self.user and not instance.com_id:
            # If com_id in user.profile is a Company object:
            if hasattr(self.user.profile.com_id, 'com_id'):
                instance.com_id = self.user.profile.com_id.com_id
            else:
                instance.com_id = self.user.profile.com_id

        if commit:
            instance.save()
        return instance

        
        
#========================
# UserProfileForm Update Form
#========================
# account/forms.py

from django import forms
from .models import UserProfile, Employee_Info




class UserProfileForm(ComIDModelForm):
    class Meta:
        model = UserProfile
        fields = ['user', 'login_emp', 'blockid', 'byear']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-control'}),
            'login_emp': forms.Select(attrs={'class': 'form-control'}),
            'blockid': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Block ID'}),
            'byear': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Business Year'}),
        }

    def __init__(self, *args, **kwargs):
        # 🔹 safely get logged-in user
        self.request_user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # 🔹 Show username in dropdown
        if 'user' in self.fields:
            self.fields['user'].label_from_instance = lambda obj: obj.username

        # 🔹 Show employee name + ID in login_emp
        if 'login_emp' in self.fields:
            self.fields['login_emp'].queryset = Employee_Info.objects.all()
            self.fields['login_emp'].label_from_instance = lambda obj: f"{obj.em_Name} ({obj.em_Id})"

        # 🔒 Edit mode → lock user field
        if self.instance and self.instance.pk:
            if 'user' in self.fields:
                self.fields['user'].disabled = True

    def save(self, commit=True):
        profile = super().save(commit=False)

        # 🔹 Auto assign logged-in user on add
        if self.request_user and not self.instance.pk:
            profile.user = self.request_user

        # 🔒 Ensure user cannot change on edit
        if self.instance.pk:
            profile.user = self.instance.user

        if commit:
            profile.save()
        return profile



from django import forms
from django.contrib.auth.models import User
from .models import UserProfile

class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['login_emp', 'blockid', 'app_page', 'byear','per_decimal']
    def __init__(self, *args, **kwargs):
        # user keyword argument বের করুন
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # যদি user থাকে, কিছু initial সেট করতে পারেন
        if self.user:
            self.fields['per_decimal'].initial = self.user.profile.per_decimal
            self.fields['blockid'].initial = self.user.profile.blockid
            self.fields['byear'].initial = self.user.profile.byear
        
        

#======================
# Land lord form
#======================

from django import forms
from .models import Landlord, Category

class LandlordForm(ComIDModelForm):
    category = forms.ModelChoiceField(
        queryset=Category.objects.all().order_by('catagory'),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="Select Category",
        label="Category"
    )
    class Meta:
        model = Landlord
        fields = ['category','LName','FName','Address','LMobile','photo']
        widgets = {
            'LName': forms.TextInput(attrs={'class': 'form-control'}),
            'FName': forms.TextInput(attrs={'class': 'form-control'}),
            'Address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'LMobile': forms.TextInput(attrs={'class': 'form-control'}),
            'photo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].label_from_instance = lambda obj: f"{obj.catagory_id} - {obj.catagory}"

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        if photo:
            if photo.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Photo size must be under 2MB")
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



# class CurrentBlockForm(forms.ModelForm):
#     class Meta:
#         model = CurrentBlock
#         fields = [ 'b_id', 'byear']  # 'com_id' removed
#         widgets = {            
#             'b_id': forms.Select(attrs={'class': 'form-control'}),
#             'byear': forms.Select(attrs={'class': 'form-control'}),
#         }