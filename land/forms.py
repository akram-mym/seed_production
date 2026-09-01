
from account.models import Landlord
from common import models
from common.helper import landmeasurement_to_sqm
from django import forms
from django.contrib.auth.models import User

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import LandOwnerBill, Landlord, Byear, Landmeasure
from account.models import Company

class LandOwnerBillForm(forms.ModelForm):
    """
    Form for creating and updating Land Owner Bills
    """
    
    class Meta:
        model = LandOwnerBill
        fields = [
            'landlord',
            'bill_date',
            'total_area_acres',
            'per_decimal_rate',
            'total_bill_amount',
            'paid_amount',
            'due_amount',
            'byear',
            'com_id',
        ]
        widgets = {
            'bill_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
                'id': 'id_bill_date'
            }),
            'total_area_acres': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.0001',
                'min': '0',
                'id': 'id_total_area_acres'
            }),
            'per_decimal_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'id': 'id_per_decimal_rate'
            }),
            'total_bill_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'readonly': 'readonly',
                'id': 'id_total_bill_amount'
            }),
            'paid_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'id': 'id_paid_amount',
                'placeholder': '0.00'
            }),
            'due_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'readonly': 'readonly',
                'id': 'id_due_amount'
            }),
            'byear': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_byear'
            }),
            'com_id': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_com_id'
            }),
            'landlord': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_landlord',
                'onchange': 'fetchLandlordDetails(this.value)'
            }),
        }
        labels = {
            'landlord': 'Land Owner',
            'bill_date': 'Bill Date',
            'total_area_acres': 'Total Area (Acres)',
            'per_decimal_rate': 'Per Decimal Rate (TK)',
            'total_bill_amount': 'Total Bill Amount (TK)',
            'paid_amount': 'Paid Amount (TK)',
            'due_amount': 'Due Amount (TK)',
            'byear': 'Business Year',
            'com_id': 'Company',
        }
        help_texts = {
            'total_area_acres': 'Enter total land area in acres (1 acre = 100 decimals)',
            'per_decimal_rate': 'Rate per decimal in Taka',
            'total_bill_amount': 'Auto-calculated (Area × Rate)',
            'paid_amount': 'Amount already paid',
            'due_amount': 'Auto-calculated (Total - Paid)',
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.landlord_id = kwargs.pop('LLordID', None)
        super().__init__(*args, **kwargs)
        
        # Filter Landlord
        if self.user and hasattr(self.user, 'profile'):
            user_profile = self.user.profile
            self.fields['landlord'].queryset = Landlord.objects.filter(
                catagory_id=1,
                com_id=user_profile.com_id,
                b_id=user_profile.blockid.b_id
            ).order_by('LName')
            
            # Set initial landlord if provided
            if self.landlord_id:
                self.fields['landlord'].initial = self.landlord_id
        else:
            self.fields['landlord'].queryset = Landlord.objects.all()
        
        # Filter byear
        self.fields['byear'].queryset = Byear.objects.filter(current_status='ON')
        
        # Filter company
        if self.user and hasattr(self.user, 'profile'):
            user_profile = self.user.profile
            if user_profile.com_id:
                self.fields['com_id'].queryset = Company.objects.filter(
                    com_id=user_profile.com_id
                )
                self.fields['com_id'].initial = user_profile.com_id
                self.fields['com_id'].widget.attrs['disabled'] = 'disabled'
            else:
                self.fields['com_id'].queryset = Company.objects.all()
        else:
            self.fields['com_id'].queryset = Company.objects.all()
        
        # Add Bootstrap classes
        for field_name, field in self.fields.items():
            if field_name not in ['total_bill_amount', 'due_amount']:
                if hasattr(field.widget, 'attrs'):
                    existing_class = field.widget.attrs.get('class', '')
                    if 'form-control' not in existing_class and 'form-select' not in existing_class:
                        field.widget.attrs['class'] = existing_class + ' form-control'
            
            if field.required:
                field.label = f"{field.label} *"

    def clean_landlord(self):
        landlord = self.cleaned_data.get('landlord')
        if not landlord:
            raise ValidationError('Please select a land owner.')
        return landlord

    def clean_total_area_acres(self):
        total_area = self.cleaned_data.get('total_area_acres')
        if total_area is not None:
            if total_area < 0:
                raise ValidationError('Total area cannot be negative.')
            if total_area > 9999.9999:
                raise ValidationError('Total area is too large.')
        return total_area

    def clean_per_decimal_rate(self):
        rate = self.cleaned_data.get('per_decimal_rate')
        if rate is not None:
            if rate < 0:
                raise ValidationError('Rate cannot be negative.')
            if rate > 999999.99:
                raise ValidationError('Rate is too high.')
        return rate

    def clean_paid_amount(self):
        paid = self.cleaned_data.get('paid_amount')
        if paid is not None:
            if paid < 0:
                raise ValidationError('Paid amount cannot be negative.')
        return paid

    def clean(self):
        cleaned_data = super().clean()
        
        total_area = cleaned_data.get('total_area_acres')
        per_decimal_rate = cleaned_data.get('per_decimal_rate')
        paid_amount = cleaned_data.get('paid_amount')
        
        # Auto-calculate total bill amount
        if total_area is not None and per_decimal_rate is not None:
            total_decimal = total_area * 100
            calculated_total = total_decimal * per_decimal_rate
            cleaned_data['total_bill_amount'] = calculated_total
        
        # Auto-calculate due amount
        total_bill_amount = cleaned_data.get('total_bill_amount')
        if total_bill_amount is not None and paid_amount is not None:
            if paid_amount > total_bill_amount:
                raise ValidationError({
                    'paid_amount': f'Paid amount ({paid_amount}) cannot be greater than total bill amount ({total_bill_amount}).'
                })
            cleaned_data['due_amount'] = total_bill_amount - paid_amount
        
        # Validate bill_date
        bill_date = cleaned_data.get('bill_date')
        if bill_date and bill_date > timezone.now().date():
            raise ValidationError({
                'bill_date': 'Bill date cannot be in the future.'
            })
        
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        
        if 'total_bill_amount' in self.cleaned_data:
            instance.total_bill_amount = self.cleaned_data['total_bill_amount']
        if 'due_amount' in self.cleaned_data:
            instance.due_amount = self.cleaned_data['due_amount']
        
        if not instance.pk:
            instance.created_at = timezone.now()
        instance.updated_at = timezone.now()
        
        if commit:
            instance.save()
            self.save_m2m()
        
        return instance


class LandmeasureForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            # ✅ ONLY catagory_id=1 AND same company landlords
            self.fields['landlord'].queryset = Landlord.objects.filter(
                catagory_id=1,
                com_id=self.user.profile.com_id,
                b_id=self.user.profile.blockid.b_id
                
            )

        # Optional styling
        self.fields['landlord'].widget.attrs.update({
            'class': 'form-select'
        })
        plot_no = forms.CharField(required=False)
        area_acres = forms.DecimalField(required=False)
        
    class Meta:
        model = Landmeasure
        fields = [
            'landlord',
            'measure_date',
            'plot_no',
            'plot_owner_id',
            'length_1_m',
            'length_2_m',
            'wedth_1_m',
            'wedth_2_m',
            'area_acres',            
            'notes',
        ]

        widgets = {            
            'measure_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'plot_owner_id': forms.Select(attrs={'class': 'form-select'}),
            'plot_no': forms.TextInput(attrs={'class': 'form-control','placeholder' : 'eg. A001-999'}),
            'length_1_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'length_2_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'wedth_1_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'wedth_2_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'area_acres': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    # 🔹 1. SERVER-SIDE AREA CALCULATION
    def clean(self):
        cleaned_data = super().clean()

        l1 = cleaned_data.get('length_1_m')
        l2 = cleaned_data.get('length_2_m')
        w1 = cleaned_data.get('wedth_1_m')
        w2 = cleaned_data.get('wedth_2_m')

        if l1 and l2 and w1 and w2:
            avg_length = (l1 + l2) / 2
            avg_width = (w1 + w2) / 2

            sqm = avg_length * avg_width
            acres = sqm / Decimal('4046.85642')            
            deci = sqm / Decimal('40.4685642')

            cleaned_data['area_acres'] = round(acres, 4)

        return cleaned_data

    # 🔹 2. AUTO plot_no + landlord logic
    def save(self, commit=True):
        instance = super().save(commit=False)      
        
        if not instance.pk and self.user:
            com_id = self.user.profile.com_id
            b_id = self.user.profile.blockid.b_id

            input_plot_no = self.cleaned_data.get('plot_no')            
            if input_plot_no and len(input_plot_no) > 0 and len(input_plot_no) <= 4:
                instance.plot_no = input_plot_no           
            instance.plot_no = f"{com_id}{b_id}P{instance.plot_no}"

        if commit:
            instance.save()

        return instance

