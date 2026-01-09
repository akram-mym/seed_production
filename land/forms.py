
from account.models import Landlord
from common import models
from common.helper import landmeasurement_to_sqm
from django import forms
from django.contrib.auth.models import User

from django import forms
from .models import Landmeasure, LandOwnerBill
from django.db.models import Max
from decimal import Decimal


class LandmeasureForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            # ✅ ONLY category_id=2 AND same company landlords
            self.fields['landlord'].queryset = Landlord.objects.filter(
                category_id=2,
                com_id=self.user.profile.com_id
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
            'length_1_m',
            'length_2_m',
            'wedth_1_m',
            'wedth_2_m',
            'area_acres',
            'plot_owner_id',
            'notes',
        ]

        widgets = {
            'measure_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'plot_no': forms.TextInput(attrs={'class': 'form-control','placeholder' : 'eg. A001-999'}),
            'length_1_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'length_2_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'wedth_1_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'wedth_2_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'area_acres': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'plot_owner_id': forms.Select(attrs={'class': 'form-select'}),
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
            b_id = self.user.profile.blockid

            input_plot_no = self.cleaned_data.get('plot_no')            
            if input_plot_no and len(input_plot_no) > 0 and len(input_plot_no) <= 4:
                instance.plot_no = input_plot_no           
            instance.plot_no = f"{com_id}{b_id}P{instance.plot_no}"

        if commit:
            instance.save()

        return instance

from django import forms
from django.db.models import Sum
from .models import LandOwnerBill, Landmeasure, Landlord

class LandOwnerBillForm(forms.ModelForm):
    class Meta:
        model = LandOwnerBill
        fields = [
            'landlord', 'bill_date', 'total_area_acres',
            'per_decimal_rate', 'total_bill_amount', 'paid_amount',
            'due_amount'
        ]
        widgets = {
            'bill_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'landlord': forms.Select(attrs={'class': 'form-select'}),
            'total_area_acres': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'per_decimal_rate': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'total_bill_amount': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'paid_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'due_amount': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        landlord = None

        # 🔹 Existing instance landlord
        if self.instance and self.instance.pk and self.instance.landlord:
            landlord = self.instance.landlord

        # 🔹 If POST/GET data has landlord selected
        if not landlord:
            landlord_id = self.data.get('landlord')
            if landlord_id:
                try:
                    landlord = Landlord.objects.get(pk=landlord_id)
                except Landlord.DoesNotExist:
                    landlord = None

        # 🔹 Only calculate totals if landlord exists
        total_area = 0
        per_decimal_rate = getattr(self.user.profile, 'per_decimal', 0) if self.user else 0
        if landlord:
            total_area = Landmeasure.objects.filter(landlord=landlord).aggregate(
                total=Sum('area_acres')
            )['total'] or 0

        total_bill = total_area * per_decimal_rate

        # 🔹 Set initial values safely
        self.fields['total_area_acres'].initial = total_area
        self.fields['per_decimal_rate'].initial = per_decimal_rate
        self.fields['total_bill_amount'].initial = total_bill
        self.fields['due_amount'].initial = total_bill - (self.instance.paid_amount or 0)

    def save(self, commit=True):
        instance = super().save(commit=False)

        # 🔹 Calculate totals again before saving
        if instance.landlord:
            instance.total_bill_amount = instance.total_area_acres * instance.per_decimal_rate
        instance.due_amount = instance.total_bill_amount - instance.paid_amount

        # 🔹 Assign logged-in user's company ID if not set
        if self.user and not instance.com_id:
            instance.com_id = self.user.profile.com_id

        if commit:
            instance.save()
        return instance
