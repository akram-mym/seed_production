from django import forms
from .models import Bank, Transaction

class BankForm(forms.ModelForm):
    class Meta:
        model = Bank
        fields = ['bank_name', 'branch','address', 'ac_title', 'router_no', 'bank_mobile','br_email', 'account_no']  # com_id remove from fields
        widgets = {
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'branch': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control'}),            
            'ac_title': forms.TextInput(attrs={'class': 'form-control'}),
            'router_no': forms.TextInput(attrs={'class': 'form-control'}),
            'br_email': forms.EmailInput(attrs={'class': 'form-control'}),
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


from django import forms
from django.utils import timezone
from .models import Cheque, Bank

class ChequeForm(forms.ModelForm):
    """
    Form for creating and editing cheques
    """
    class Meta:
        model = Cheque
        fields = [
            'cheque_number', 'bank', 'issue_date', 'issued_to', 
            'amount', 'status', 'used_date', 'notes'
        ]
        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'used_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control'}),
            'cheque_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter cheque number'}),
            'issued_to': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter payee name'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Additional notes...'}),
            'bank': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'cheque_number': 'Cheque Number',
            'bank': 'Bank Account',
            'issue_date': 'Issue Date',
            'issued_to': 'Issued To (Payee)',
            'amount': 'Amount (₹)',
            'status': 'Cheque Status',
            'used_date': 'Date Used',
            'notes': 'Additional Notes',
        }
        help_texts = {
            'cheque_number': 'Enter the unique cheque leaf number',
            'amount': 'Enter the amount in rupees',
            'used_date': 'Leave blank to auto-set when marked as used',
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.company = kwargs.pop('company', None)
        super().__init__(*args, **kwargs)
        
        # Filter banks by company
        if self.company:
            self.fields['bank'].queryset = Bank.objects.filter(com_id=self.company)
        
        # Add Bootstrap classes and styling
        for field_name, field in self.fields.items():
            if not isinstance(field.widget, (forms.CheckboxInput, forms.RadioSelect)):
                if not field.widget.attrs.get('class'):
                    field.widget.attrs['class'] = 'form-control'
                field.widget.attrs['class'] += ' form-control-lg'
        
        # Custom validation rules
        self.fields['amount'].widget.attrs['min'] = '0'
        
        # Make some fields required
        self.fields['cheque_number'].required = True
        self.fields['bank'].required = True
        
        # Initial values
        if not self.instance.pk:  # New cheque
            self.fields['issue_date'].initial = timezone.now().date()
            self.fields['status'].initial = 'available'

    def clean_cheque_number(self):
        """Validate cheque number uniqueness"""
        cheque_number = self.cleaned_data.get('cheque_number')
        
        # Check if cheque number exists (excluding current instance)
        queryset = Cheque.objects.filter(cheque_number=cheque_number)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise forms.ValidationError("This cheque number already exists. Please use a unique number.")
        
        return cheque_number

    def clean_amount(self):
        """Validate amount is positive"""
        amount = self.cleaned_data.get('amount')
        if amount and amount < 0:
            raise forms.ValidationError("Amount cannot be negative.")
        return amount

    def clean(self):
        """Cross-field validation"""
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        used_date = cleaned_data.get('used_date')
        issue_date = cleaned_data.get('issue_date')
        
        # Validate used_date based on status
        if status == 'used' and not used_date:
            cleaned_data['used_date'] = timezone.now().date()
        
        # Validate issue_date not in future
        if issue_date and issue_date > timezone.now().date():
            raise forms.ValidationError("Issue date cannot be in the future.")
        
        # Validate used_date is after issue_date
        if used_date and issue_date and used_date < issue_date:
            raise forms.ValidationError("Used date cannot be before issue date.")
        
        return cleaned_data


class ChequeGenerationForm(forms.Form):
    """
    Form for generating multiple cheques at once
    """
    bank = forms.ModelChoiceField(
        queryset=Bank.objects.none(),
        widget=forms.Select(attrs={'class': 'form-control form-control-lg'}),
        label="Select Bank Account",
        empty_label="-- Choose a bank --"
    )
    
    prefix = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'e.g., CHQ-2024-'
        }),
        label="Cheque Number Prefix",
        help_text="Optional prefix for cheque numbers"
    )
    
    start_number = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Starting number'
        }),
        label="Start Number"
    )
    
    end_number = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Ending number'
        }),
        label="End Number"
    )
    
    issue_date = forms.DateField(
        initial=timezone.now().date,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control form-control-lg'
        }),
        label="Issue Date"
    )
    
    status = forms.ChoiceField(
        choices=Cheque.STATUS_CHOICES,
        initial='available',
        widget=forms.Select(attrs={'class': 'form-control form-control-lg'}),
        label="Default Status"
    )

    def __init__(self, *args, **kwargs):
        company = kwargs.pop('company', None)
        super().__init__(*args, **kwargs)
        
        if company:
            self.fields['bank'].queryset = Bank.objects.filter(com_id=company)

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('start_number')
        end = cleaned_data.get('end_number')
        
        if start and end and end < start:
            raise forms.ValidationError("End number must be greater than or equal to start number.")
        
        return cleaned_data

    def get_cheque_count(self):
        """Calculate number of cheques to generate"""
        start = self.cleaned_data.get('start_number', 0)
        end = self.cleaned_data.get('end_number', 0)
        return end - start + 1 if end >= start else 0


class ChequeSearchForm(forms.Form):
    """
    Form for searching/filtering cheques
    """
    cheque_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by cheque number...'
        })
    )
    
    bank = forms.ModelChoiceField(
        queryset=Bank.objects.none(),
        required=False,
        empty_label="All Banks",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    status = forms.ChoiceField(
        choices=[('', 'All Status')] + Cheque.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    amount_min = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min amount'
        })
    )
    
    amount_max = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Max amount'
        })
    )

    def __init__(self, *args, **kwargs):
        company = kwargs.pop('company', None)
        super().__init__(*args, **kwargs)
        
        if company:
            self.fields['bank'].queryset = Bank.objects.filter(com_id=company)


class ChequeBulkActionForm(forms.Form):
    """
    Form for bulk actions on cheques
    """
    ACTION_CHOICES = [
        ('mark_used', 'Mark as Used'),
        ('mark_available', 'Mark as Available'),
        ('mark_cancelled', 'Mark as Cancelled'),
        ('delete', 'Delete Selected'),
        ('export', 'Export to CSV'),
    ]
    
    action = forms.ChoiceField(choices=ACTION_CHOICES)
    cheque_ids = forms.CharField(widget=forms.HiddenInput())


class ChequeVerificationForm(forms.Form):
    """
    Form for cheque verification
    """
    cheque_number = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter cheque number to verify'
        }),
        label="Cheque Number"
    )
    
    amount = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter amount (optional)'
        }),
        label="Verify Amount"
    )
    
    verification_note = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Add verification notes...'
        }),
        label="Verification Notes"
    )
    
    
class TransactionForm(forms.ModelForm):
    
    class Meta:
        model = Transaction
        fields = [
            'bank',
            'cheque_number',
            'type',
            'amount',
            'description',
            'reference_no'
        ]

        widgets = {
            'bank': forms.Select(attrs={'class': 'form-control'}),
            'cheque_number': forms.Select(attrs={'class': 'form-control'}),
            'type': forms.Select(attrs={'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control'}),
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'reference_no': forms.TextInput(attrs={'class': 'form-control'}),
        }    