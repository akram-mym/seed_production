# seed_growers/forms.py

from datetime import date
from decimal import Decimal, InvalidOperation

from django import forms
from django.core.exceptions import ValidationError

from account.models import Landlord
from .models import CgBill, CGBank, SeedProductionInfo


# ============================================================================
# BASE FORM CLASSES
# ============================================================================

class ComIDModelForm(forms.ModelForm):
    """
    Base ModelForm that automatically sets com_id from logged-in user.
    """
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        if self.user and hasattr(self.user, 'profile') and hasattr(instance, 'com_id'):
            instance.com_id = self.user.profile.com_id
        
        if commit:
            instance.save()
        
        return instance


class BaseDecimalField(forms.DecimalField):
    """Reusable Decimal field with common configuration."""
    
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('max_digits', 10)
        kwargs.setdefault('decimal_places', 2)
        kwargs.setdefault('min_value', 0)
        kwargs.setdefault('initial', 0)
        kwargs.setdefault('widget', forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control'}))
        super().__init__(*args, **kwargs)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def validate_decimal(value, label="Value"):
    """Reusable decimal validator."""
    if value is None:
        return Decimal('0.00')
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError(f"{label} must be a valid decimal number.")


def validate_non_negative(value, label="Value"):
    """Validate that a value is not negative."""
    if value is not None and value < 0:
        raise ValidationError(f"{label} cannot be negative.")
    return value


def validate_max(value, max_value, label="Value"):
    """Validate that a value does not exceed max."""
    if value is not None and value > max_value:
        raise ValidationError(f"{label} cannot exceed {max_value}.")
    return value


def get_grower_queryset(com_id=None, status='ON'):
    """Get queryset of growers (category 4)."""
    qs = Landlord.objects.filter(catagory=4)
    if status:
        qs = qs.filter(status=status)
    if com_id:
        qs = qs.filter(com_id=com_id)
    return qs.order_by('LName')


# ============================================================================
# CG BILL FORM
# ============================================================================

class CgBillForm(ComIDModelForm):
    """Form for creating and editing CG bills."""
    
    sfdate = forms.DateField(
        required=True,
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control'},
            format='%Y-%m-%d'
        )
    )
    
    cc_ID = forms.ModelChoiceField(
        queryset=Landlord.objects.none(),
        required=True,
        empty_label="-- Select Landlord --",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    credit_bill = BaseDecimalField(label="Credit Amount")
    debt_bill = BaseDecimalField(label="Debt Amount")
    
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
        fields = ['sfdate', 'cc_ID', 'credit_bill', 'debt_bill', 'Descr', 'image']
    
    def __init__(self, *args, **kwargs):
        self.com_id = kwargs.pop('com_id', None)
        super().__init__(*args, **kwargs)
        
        # Restrict to current or past dates
        self.fields['sfdate'].widget.attrs['max'] = date.today().strftime('%Y-%m-%d')
        
        # Dynamic landlord filtering
        self._setup_landlord_queryset()
    
    def _setup_landlord_queryset(self):
        """Set up the landlord queryset based on company ID."""
        qs = get_grower_queryset(com_id=self.com_id)
        self.fields['cc_ID'].queryset = qs
        
        # Preserve selected landlord during edit
        if self.instance and self.instance.pk and self.instance.cc_ID:
            existing = Landlord.objects.filter(pk=self.instance.cc_ID.pk)
            self.fields['cc_ID'].queryset = qs | existing
    
    def clean_credit_bill(self):
        return validate_decimal(self.cleaned_data.get('credit_bill'), "Credit bill")
    
    def clean_debt_bill(self):
        return validate_decimal(self.cleaned_data.get('debt_bill'), "Debt bill")
    
    def clean_sfdate(self):
        sfdate = self.cleaned_data.get('sfdate')
        if sfdate and sfdate > date.today():
            raise ValidationError("Date cannot be in the future.")
        return sfdate
    
    def clean(self):
        """Cross-field validation."""
        cleaned_data = super().clean()
        credit = cleaned_data.get('credit_bill', Decimal('0.00'))
        debt = cleaned_data.get('debt_bill', Decimal('0.00'))
        
        # Optional: Ensure at least one amount is entered
        if credit == Decimal('0.00') and debt == Decimal('0.00'):
            raise ValidationError("Either Credit or Debt amount must be entered.")
        
        return cleaned_data


# ============================================================================
# CG BANK FORM
# ============================================================================

class CGBankForm(forms.ModelForm):
    """Form for creating and editing CG bank accounts."""
    
    class Meta:
        model = CGBank
        fields = ['LLid', 'BankName', 'AcTitle', 'AcNo', 'Branch', 'RouterNo']
        widgets = {
            'LLid': forms.Select(attrs={'class': 'form-select'}),
            'BankName': forms.TextInput(attrs={'class': 'form-control'}),
            'AcTitle': forms.TextInput(attrs={'class': 'form-control'}),
            'AcNo': forms.TextInput(attrs={'class': 'form-control'}),
            'Branch': forms.TextInput(attrs={'class': 'form-control'}),
            'RouterNo': forms.TextInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'LLid': 'Landlord',
            'BankName': 'Bank Name',
            'AcTitle': 'Account Title',
            'AcNo': 'Account Number',
            'Branch': 'Branch Name',
            'RouterNo': 'Routing Number',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['LLid'].queryset = get_grower_queryset(status='ON')
    
    def clean_AcNo(self):
        """Ensure account number is provided and unique."""
        ac_no = self.cleaned_data.get('AcNo', '').strip()
        if not ac_no:
            raise ValidationError("Account number is required.")
        
        # Check for duplicates (excluding current instance)
        qs = CGBank.objects.filter(AcNo=ac_no)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        
        if qs.exists():
            raise ValidationError(f"Account number '{ac_no}' already exists for another landlord.")
        
        return ac_no


# ============================================================================
# SEED PRODUCTION INFO FORM
# ============================================================================

class SeedProductionInfoForm(ComIDModelForm):
    """Form for creating and editing seed production information."""
    
    class Meta:
        model = SeedProductionInfo
        fields = [
            'person',
            'land_acreage',
            'seed_type',
            'row_quantity',
            'grad_loss',
            'seed_rate',
            'byear',
            'remarks',
        ]
        widgets = {
            'person': forms.Select(attrs={'class': 'form-select'}),
            'land_acreage': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'e.g., 5.50'
            }),
            'seed_type': forms.Select(attrs={'class': 'form-select'}),
            'row_quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'e.g., 1000.00'
            }),
            'grad_loss': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'max': '100',
                'placeholder': 'e.g., 10 (for 10%)'
            }),
            'seed_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'e.g., 50.00'
            }),
            'byear': forms.Select(attrs={'class': 'form-select'}),
            'remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional notes...'
            }),
        }
        labels = {
            'person': 'Landlord',
            'land_acreage': 'Land Area (Acre)',
            'seed_type': 'Seed Category',
            'row_quantity': 'Gross Seed (KG)',
            'grad_loss': 'Germination Loss (%)',
            'seed_rate': 'Seed Rate (Tk/KG)',
            'byear': 'Business Year',
            'remarks': 'Remarks',
        }
        help_texts = {
            'grad_loss': 'Enter loss percentage (e.g., 10 for 10%)',
            'row_quantity': 'Total seed before loss calculation',
            'seed_rate': 'Price per KG',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Get company ID from user
        com_id = None
        if self.user and hasattr(self.user, 'profile'):
            com_id = self.user.profile.com_id
        
        # Filter landlords by company and category
        self.fields['person'].queryset = get_grower_queryset(com_id=com_id, status='ON')
        
        # Make fields optional with proper defaults
        self._set_optional_fields()
    
    def _set_optional_fields(self):
        """Set optional fields with proper defaults."""
        optional_fields = ['land_acreage', 'row_quantity', 'grad_loss', 'seed_rate', 'byear']
        for field_name in optional_fields:
            if field_name in self.fields:
                self.fields[field_name].required = False
    
    def clean_row_quantity(self):
        value = self.cleaned_data.get('row_quantity')
        return validate_non_negative(value, "Row quantity")
    
    def clean_grad_loss(self):
        value = self.cleaned_data.get('grad_loss')
        if value is not None:
            value = validate_non_negative(value, "Germination loss")
            value = validate_max(value, 100, "Germination loss")
        return value
    
    def clean_seed_rate(self):
        value = self.cleaned_data.get('seed_rate')
        return validate_non_negative(value, "Seed rate")
    
    def clean_land_acreage(self):
        value = self.cleaned_data.get('land_acreage')
        return validate_non_negative(value, "Land acreage")
    
    def clean(self):
        """Cross-field validation."""
        cleaned_data = super().clean()
        
        row_quantity = cleaned_data.get('row_quantity')
        grad_loss = cleaned_data.get('grad_loss')
        seed_rate = cleaned_data.get('seed_rate')
        
        # If any production field is filled, ensure all are filled
        production_fields = [row_quantity, grad_loss, seed_rate]
        filled_count = sum(1 for f in production_fields if f is not None and f > 0)
        
        if 0 < filled_count < len(production_fields):
            raise ValidationError(
                "If you enter production data, please fill all fields: "
                "Gross Seed, Germination Loss, and Seed Rate."
            )
        
        return cleaned_data


# ============================================================================
# ADDITIONAL UTILITY FORMS (Optional)
# ============================================================================

class DateRangeSearchForm(forms.Form):
    """Form for date range search."""
    
    from_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    to_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search...'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        from_date = cleaned_data.get('from_date')
        to_date = cleaned_data.get('to_date')
        
        if from_date and to_date and from_date > to_date:
            raise ValidationError("From date cannot be after To date.")
        
        return cleaned_data


class BulkActionForm(forms.Form):
    """Form for bulk actions on records."""
    
    action = forms.ChoiceField(
        choices=[
            ('', '-- Select Action --'),
            ('delete', 'Delete Selected'),
            ('export', 'Export Selected'),
        ],
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    selected_ids = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )


# ============================================================================
# FORM FACTORY (Optional - for dynamic form creation)
# ============================================================================

def create_dynamic_form(model, fields, exclude=None, widgets=None, labels=None, help_texts=None):
    """
    Factory function to create dynamic ModelForms.
    
    Usage:
        MyForm = create_dynamic_form(
            model=MyModel,
            fields=['field1', 'field2'],
            widgets={'field1': forms.TextInput(attrs={'class': 'form-control'})}
        )
    """
    class Meta:
        model = model
        fields = fields
        if exclude:
            exclude = exclude
        if widgets:
            widgets = widgets
        if labels:
            labels = labels
        if help_texts:
            help_texts = help_texts
    
    attrs = {'Meta': Meta}
    return type(f'{model.__name__}Form', (forms.ModelForm,), attrs)