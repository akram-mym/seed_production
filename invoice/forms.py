from django import forms
from .models import InvoiceList

from django import forms
from .models import InvoiceList

class InvoiceListForm(forms.Form):
    issue_for = forms.ModelChoiceField(
        queryset=None,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    type_issue = forms.ChoiceField(
        choices=InvoiceList._meta.get_field('type_issue').choices,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    start_number = forms.IntegerField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Start Invoice Number'
        })
    )
    end_number = forms.IntegerField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'End Invoice Number'
        })
    )

    def __init__(self, *args, **kwargs):
        employee_qs = kwargs.pop('employee_qs', None)
        super().__init__(*args, **kwargs)
        if employee_qs is not None:
            self.fields['issue_for'].queryset = employee_qs

from django import forms
from django.forms import inlineformset_factory
from .models import InvoiceList, InvoiceItem

class InvoiceListForm1(forms.ModelForm):
    invoice_no = forms.ModelChoiceField(
        queryset=InvoiceList.objects.all().order_by('invoice_no'),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="Select Invoice No",
        label="Invoice No"
    )

    class Meta:
        model = InvoiceList
        fields = ['invoice_no']

    def __init__(self, *args, **kwargs):
        employee_qs = kwargs.pop('employee_qs', None)
        super().__init__(*args, **kwargs)
        if employee_qs is not None:
            # If you also want to filter invoices by employee
            self.fields['invoice_no'].queryset = InvoiceList.objects.filter(issue_for__in=employee_qs)
        
        
        

class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ['product', 'quantity', 'unit_price']

# Inline formset
InvoiceItemFormSet = inlineformset_factory(
    InvoiceList, InvoiceItem, form=InvoiceItemForm,
    extra=1, can_delete=True
)
