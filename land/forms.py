
from account.models import Landlord
from common import models
from common.helper import landmeasurement_to_sqm
from django import forms
from django.contrib.auth.models import User

from django import forms
from .models import LandOwnerPayment, Landmeasure, LandOwnerBill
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

