from django import forms
from .models import Bank

class BankForm(forms.ModelForm):
    class Meta:
        model = Bank
        fields = ['bank_name', 'branch', 'ac_title', 'router_no', 'bank_mobile', 'account_no']  # com_id remove from fields
        widgets = {
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'branch': forms.TextInput(attrs={'class': 'form-control'}),
            'ac_title': forms.TextInput(attrs={'class': 'form-control'}),
            'router_no': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'account_no': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)  # get user from view
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Assign com_id from user profile
        if self.user and hasattr(self.user, 'profile') and hasattr(self.user.profile, 'com_id'):
            instance.com_id = self.user.profile.com_id

        if commit:
            instance.save()
        return instance
