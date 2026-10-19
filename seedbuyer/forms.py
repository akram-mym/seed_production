from django import forms
from django.core.serializers import python
from .models import SBCBill, SBCSeedRateBill
from account.models import Byear, Landlord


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
            'byear',
        ]

        labels = {
            'debt_bill': 'Total Seed Bill',
            'credit_bill': 'Partially Paid Bill by Seed Buyer',
            'cc_ID': 'Seed Buyer',
            'sms_status': 'Send SMS',
            'image': 'Money Received Image',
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
                choices=[
                    ('No', 'No'),
                    ('Yes', 'Yes')
                ],
                attrs={'class': 'form-select'}
            ),
        }

   

  
    def __init__(self, *args, **kwargs):

            # Get company and user from view
            self.company = kwargs.pop('company', None)
            user = kwargs.pop('user', None)

            super().__init__(*args, **kwargs)

            # Landlord / CC
            self.fields['cc_ID'].queryset = (
                Landlord.objects
                .filter(
                    catagory_id=3,
                    status='ON'
                )
                .order_by('FName', 'LName')
            )

            # Business Year filtered by company
            if self.company:
                self.fields['byear'].queryset = (
                    Byear.objects
                    .filter(com_id=self.company)
                    .order_by('-byear')
                )
            else:
                self.fields['byear'].queryset = Byear.objects.none()

            # Business Year required
            self.fields['byear'].required = True
            self.fields['byear'].label = 'Business Year'

            self.fields['byear'].widget.attrs.update({
                'class': 'form-select',
                'required': 'required',
            })

            # Automatically select current Business Year
            # Only for new forms, not edit forms
            if self.company and not self.instance.pk:

                current_year = Byear.objects.filter(
                    com_id=self.company,
                    current_status='ON'
                ).first()

                if current_year:
                    self.initial['byear'] = current_year.pk
    


            
        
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
    
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
    
            self.fields['cc_ID'].queryset = Landlord.objects.filter(
                catagory_id=3,
                status = 'ON'
            )


from django import forms
from .models import SBCBill, Landlord, Byear

class BillAnalysisForm(forms.Form):
    # তারিখ ফিল্টার
    start_date = forms.DateField(
        required=False, 
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    end_date = forms.DateField(
        required=False, 
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    
    # ল্যান্ডলর্ড ফিল্টার
    landlord = forms.ModelChoiceField(
        queryset=Landlord.objects.filter(catagory_id=3),
        required=False,
        empty_label="সব ল্যান্ডলর্ড"
    )
    
    # অর্থবছর ফিল্টার
    byear = forms.ModelChoiceField(
        queryset=Byear.objects.all(),
        required=False,
        empty_label="সব অর্থবছর"
    )
    
    # চার্ট টাইপ নির্বাচন
    chart_type = forms.ChoiceField(
        choices=[
            ('line', 'লাইন চার্ট'),
            ('bar', 'বার চার্ট'),
            ('pie', 'পাই চার্ট'),
        ],
        initial='line',
        widget=forms.RadioSelect
    )            