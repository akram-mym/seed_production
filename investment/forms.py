
from django import forms
from .models import Investment, Own_Investment

class InvestmentForm(forms.ModelForm):
    class Meta:
        model = Investment
        fields = ['amount', 'investment_date', 'note', 'invest_receipt']
        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter amount'
            }),
            'investment_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional note'
            }),
            'invest_receipt': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
        }
    def clean_amount(self):
            amount = self.cleaned_data.get('amount')
            if amount <= 0:
                raise forms.ValidationError("Amount must be greater than zero.")
            return amount

class OwnInvestmentForm(forms.ModelForm):
    class Meta:
        model = Own_Investment
        fields = ['amount', 'investment_date', 'note', 'invest_receipt']
        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter amount'
            }),
            'investment_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional note'
            }),
            'invest_receipt': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
        }
    def clean_amount(self):
            amount = self.cleaned_data.get('amount')
            if amount <= 0:
                raise forms.ValidationError("Amount must be greater than zero.")
            return amount
