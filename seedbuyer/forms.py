from django import forms
from .models import SBCBill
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
        widgets = {
            'bill_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'cc_ID': forms.Select(attrs={'class': 'form-select'}),
            'debt_bill': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'credit_bill': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'Descr': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'sms_status': forms.Select(
                choices=[('No', 'No'), ('Yes', 'Yes')],
                attrs={'class': 'form-select'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cc_ID'].queryset = Landlord.objects.filter(category_id=8)
