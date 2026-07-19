
from decimal import Decimal
from account.models import Landlord
from .models import BussinessShareInvest, PrimaryShareInvest
from django import forms


from account.models import Landlord
from .models import PrimaryShareInvest
from django import forms
from django.db.models import Sum
from decimal import Decimal


class PrimaryShareInvestForm(forms.ModelForm):

    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=True,
        error_messages={'required': 'Please enter an investment amount'},
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Investment Amount'
        })
    )

    class Meta:
        model = PrimaryShareInvest
        fields = (
            'landlord',
            'amount',
            'received_date',
            'total_share_invest',
            'description'
        )
        widgets = {
            'landlord': forms.Select(attrs={'class': 'form-select'}),
            'received_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'total_share_invest': forms.NumberInput(attrs={
                'class': 'form-control',
                
            }),
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Any remarkable notes'
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if user:
            self.fields['landlord'].queryset = Landlord.objects.filter(
                com_id=user.profile.com_id,
                status='ON',
                category_id=5
            )

    def clean(self):
        cleaned_data = super().clean()

        landlord = cleaned_data.get('landlord')
        amount = cleaned_data.get('amount') or Decimal('0')

        # if landlord:
        #     existing_total = (
        #         PrimaryShareInvest.objects
        #         .filter(landlord=landlord)
        #         .aggregate(total=Sum('amount'))['total']
        #         or Decimal('0')
        #     )

        #     cleaned_data['total_share_invest'] = existing_total + amount
        # else:
        #     cleaned_data['total_share_invest'] = Decimal('0')

        # return cleaned_data

 
 
 
            
from django import forms
from .models import BussinessShareInvest, PrimaryShareInvest

class BussinessShareInvestForm(forms.ModelForm):

    # 🔹 PrimaryShareInvest dropdown
    primary_share = forms.ModelChoiceField(
        queryset=PrimaryShareInvest.objects.none(),
        label="Investor (Primary Share)",
        widget=forms.Select(attrs={'class': 'form-control', 'required': True})
    )

    class Meta:
        model = BussinessShareInvest
        fields = (
            'primary_share',   # ✅ custom field
            'amount',
            'received_date',
            'payable_date',
            'rate',
            'note',
        )

        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Investment Amount',
                'required': True
            }),
            'received_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'payable_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Rate',
                'required': True
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Any remarkable terms or notes'
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if user:
            self.fields['primary_share'].queryset = PrimaryShareInvest.objects.filter(
                landlord__com_id=user.profile.com_id,
                landlord__status='ON',
                landlord__category_id=5
            ).order_by('landlord__LName')
        else:
            self.fields['primary_share'].queryset = PrimaryShareInvest.objects.none()
