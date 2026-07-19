from django import forms
from .models import SBCBill, SBCSeedRateBill
from account.models import Landlord


class SBCBillForm(forms.ModelForm):

    class Meta:
        model = SBCBill

        fields = [
            'bill_date',
            'cc_ID',
            'debt_bill',
            'credit_bill',
            'Descr',
            'image',
            'sms_status',
        ]

        labels = {
            'debt_bill': 'Total Seed Bill',
            'credit_bill': 'Partially Paid Bill by Seed Buyer',
            'cc_ID' : 'Seed Buyer',
            'sms_status': 'Send SMS',
            'image': ' Money Received Image',
        }

        widgets = {

            'bill_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'cc_ID': forms.Select(attrs={
                'class': 'form-select'
            }),

            'debt_bill': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Enter Total Seed Bill'
            }),

            'credit_bill': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Enter Paid Seed Bill'
            }),

            'Descr': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2
            }),

            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),

            'sms_status': forms.Select(
                choices=[('No', 'No'), ('Yes', 'Yes')],
                attrs={'class': 'form-select'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['cc_ID'].queryset = Landlord.objects.filter(
            category_id=4
        )
        
from django import forms
from .models import SBCSeedRateBill

class SBCSeedRateBillForm(forms.ModelForm):
    class Meta:
        model = SBCSeedRateBill
        fields = [
            'cc_ID',
            'seed_type',
            'seed_amount',
            'seed_rate',
            'image',
        ]

        widgets = {
            'cc_ID': forms.Select(attrs={'class': 'form-control','label' : 'Seed Buyer', 'required' : True}),
            'seed_type': forms.Select(attrs={'class': 'form-control', 'required' : True}),
            'seed_amount': forms.NumberInput(attrs={'class': 'form-control', 'step':'0.01', 'required' : True}),
            'seed_rate': forms.NumberInput(attrs={'class': 'form-control', 'step':'0.01', 'required' : True}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        amount = cleaned_data.get("seed_amount") or 0
        rate = cleaned_data.get("seed_rate") or 0

        # Auto-calculate total bill
        cleaned_data["seed_bill"] = amount * rate
        return cleaned_data