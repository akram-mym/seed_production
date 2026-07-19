from decimal import Decimal, InvalidOperation
from django import forms
from datetime import date
from datetime import datetime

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
    
    
#==================
#CGBill from
#==================

from decimal import Decimal, InvalidOperation
from django import forms
from .models import CgBill, Landlord, SeedProductionInfo

class CgBillForm(ComIDModelForm):
    sfdate = forms.DateField(
    input_formats=['%Y-%m-%d'],
    widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')
)

    cc_ID = forms.ModelChoiceField(
        queryset=Landlord.objects.none(),
        required=True,
        empty_label="-- Select Landlord --",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    credit_bill = forms.DecimalField(
        initial=0,
        max_digits=10,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control'})
    )

    debt_bill = forms.DecimalField(
        initial=0,
        max_digits=10,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control'})
    )

    image = forms.ImageField(
        required=True,
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'})
    )

    Descr = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'rows': 2,
            'cols': 40,
            'placeholder': 'Enter description...',
            'class': 'form-control'
        })
    )

    class Meta:
        model = CgBill
        fields = ["sfdate", "cc_ID", "credit_bill", "debt_bill", "Descr", "image"]

    def __init__(self, *args, **kwargs):
        com_id = kwargs.pop('com_id', None)
        super().__init__(*args, **kwargs)

        # 🔹 Dynamically filter dropdown based on com_id
        if com_id:
            qs = Landlord.objects.filter(com_id=com_id, category_id=3).order_by('LName')
            self.fields['cc_ID'].queryset = qs
        else:
            self.fields['cc_ID'].queryset = Landlord.objects.none()

        # Optional: preserve previously selected value if POST
        if self.instance and self.instance.pk:
            self.fields['cc_ID'].queryset = self.fields['cc_ID'].queryset | Landlord.objects.filter(pk=self.instance.cc_ID.pk)

    def clean_credit_bill(self):
        value = self.cleaned_data.get('credit_bill')
        return self._validate_decimal(value, "Credit bill")

    def clean_debt_bill(self):
        value = self.cleaned_data.get('debt_bill')
        return self._validate_decimal(value, "Debt bill")

    def _validate_decimal(self, value, label):
        """Reusable decimal validator."""
        try:
            return Decimal(value)
        except (InvalidOperation, TypeError):
            raise forms.ValidationError(f"{label} must be a decimal number.")


#===============
# CG Bank Form
#===============

from django import forms
from .models import CGBank
from account.models import Landlord  # Adjust import path if needed

class CGBankForm(forms.ModelForm):
    class Meta:
        model = CGBank
        # Rearranged fields: LLid, BankName, AcTitle, AcNo, Branch
        fields = ['LLid', 'BankName', 'AcTitle', 'AcNo', 'Branch','RouterNo']
        widgets = {
            'LLid': forms.Select(attrs={'class': 'form-select'}),
            'BankName': forms.TextInput(attrs={'class': 'form-control'}),
            'AcTitle': forms.TextInput(attrs={'class': 'form-control'}),
            'AcNo': forms.TextInput(attrs={'class': 'form-control'}),
            'Branch': forms.TextInput(attrs={'class': 'form-control'}),
            'RouterNo': forms.TextInput(attrs={'class': 'form-control'}),
        }
        
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter LLid choices to Person objects with category=3
        self.fields['LLid'].queryset = Landlord.objects.filter(category=3)


class SeedProductionInfoForm(ComIDModelForm):
    class Meta:
        model = SeedProductionInfo
        fields = ['person','seed_type','land_acreage', 'quantity','seed_rate','total_price', 'remarks']
        widgets = {
            'person': forms.Select(attrs={'class': 'form-select'}),
            'land_acreage': forms.NumberInput(attrs={'step': '0.01'}),
            'seed_type': forms.Select(attrs={'class': 'form-select'}),            
            'quantity': forms.NumberInput(attrs={'step': '0.01'}),
            'seed_rate': forms.NumberInput(attrs={'step': '0.01'}),
            'total_price': forms.NumberInput(attrs={'step': '0.01','readonly': 'readonly','class': 'form-control'}),
            'remarks': forms.Textarea(attrs={'rows': 3}),
        }   