from django import forms
from .models import Product, ProductCompany

class ProductCompanyForm(forms.ModelForm):
    class Meta:
        model = ProductCompany
        exclude = ('com_id',)  # automatically includes all other fields
        
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Enter company name',
                'autocomplete': 'organization'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3, 
                'placeholder': 'Enter company address',
                'autocomplete': 'street-address'
            }),
            'contract_person': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Enter contact person name',
                'autocomplete': 'name'
            }),
            'contact_number': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Enter contact number',
                'autocomplete': 'tel'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Enter email address',
                'autocomplete': 'email'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control',
                'placeholder': 'Select status'
            }),
        }

        labels = {
            'name': 'Company Name',
            'address': 'Address',
            'contract_person': 'Contact Person',
            'contact_number': 'Contact Number',
            'email': 'Email Address',
        }

        error_messages = {
            'name': {
                'required': 'Company name is required.',
                'max_length': 'Company name is too long.',
            },
            'email': {
                'required': 'Email address is required.',
                'invalid': 'Please enter a valid email address.',
            },
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add required field indicators
        for field_name, field in self.fields.items():
            if field.required:
                field.widget.attrs['required'] = 'required'
                field.label = f'{field.label} *'
        
        # Set default status to 'ON' for new records
        if not self.instance.pk:
            self.fields['status'].initial = 'ON'
    
    def clean_contact_number(self):
        contact_number = self.cleaned_data.get('contact_number')
        if contact_number:
            # Remove non-digit characters for validation
            digits = ''.join(filter(str.isdigit, contact_number))
            if len(digits) < 10:
                raise forms.ValidationError("Please enter a valid contact number with at least 10 digits.")
        return contact_number
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Check if email already exists (for new records only)
            if self.instance.pk is None:
                if ProductCompany.objects.filter(email=email).exists():
                    raise forms.ValidationError("This email is already registered with another company.")
            else:
                # For updates, check if email exists for other companies
                if ProductCompany.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError("This email is already registered with another company.")
        return email
    
    
    
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['product_name', 'product_type', 'status']
        widgets = {
            'product_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter product name'}),
            'product_type': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'product_name': 'Product Name',
            'product_type': 'Product Type',
            'status': 'Status',
        }
        
        
# ========================
# New Form for CompanyDeliveryInvoice     
# ========================   
from django import forms
from django.utils import timezone
from .models import CompanyDeliveryInvoice
from account.models import Landlord

class CompanyDeliveryInvoiceForm(forms.ModelForm):
    class Meta:
        model = CompanyDeliveryInvoice
        fields = ['person', 'invoice_no', 'invoice_date', 'delivery_by']
        
        widgets = {
            'person': forms.Select(attrs={
                'class': 'form-control select2',
                'placeholder': 'Select Person',
                'data-placeholder': 'Select a person...',
            }),
            'invoice_no': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter invoice number',
                'autocomplete': 'off'
            }),
            'invoice_date': forms.DateInput(attrs={
                'class': 'form-control datepicker',
                'type': 'date',
                'placeholder': 'Select invoice date'
            }),
            'delivery_by': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter delivery person/company name',
                'autocomplete': 'off'
            }),
        }
        
        labels = {
            'person': 'Customer/Person',
            'invoice_no': 'Invoice Number',
            'invoice_date': 'Invoice Date',
            'delivery_by': 'Delivered By',
        }
        
        help_texts = {
            'person': 'Select a person from category 3.',
            'invoice_no': 'Enter a unique invoice number.',
            'invoice_date': 'Date when the invoice was issued.',
            'delivery_by': 'Optional: Person or company who delivered the goods.',
        }
        
        error_messages = {
            'invoice_no': {
                'required': 'Invoice number is required.',
                'unique': 'This invoice number already exists.',
            },
            'invoice_date': {
                'required': 'Invoice date is required.',
                'invalid': 'Please enter a valid date.',
            },
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filter persons with category_id = 3
        self.fields['person'].queryset = Landlord.objects.filter(category_id=3)
        
        # Add required field indicators
        for field_name in ['person', 'invoice_no', 'invoice_date']:
            self.fields[field_name].widget.attrs['required'] = 'required'
            self.fields[field_name].label = f'{self.fields[field_name].label} *'
        
        # Set default invoice date to today
        if not self.instance.pk:
            self.fields['invoice_date'].initial = timezone.now().date()
        
        # Add Select2 class if using Select2
        if 'select2' in self.fields['person'].widget.attrs.get('class', ''):
            self.fields['person'].widget.attrs.update({
                'data-minimum-input-length': '0',
                'data-ajax--delay': '250',
            })
    
    def clean_invoice_no(self):
        invoice_no = self.cleaned_data.get('invoice_no')
        
        if invoice_no:
            # Strip whitespace
            invoice_no = invoice_no.strip()
            
            # Check for uniqueness
            qs = CompanyDeliveryInvoice.objects.filter(invoice_no__iexact=invoice_no)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            
            if qs.exists():
                raise forms.ValidationError("This invoice number already exists.")
        
        return invoice_no
    
    def clean_invoice_date(self):
        invoice_date = self.cleaned_data.get('invoice_date')
        
        if invoice_date:
            # Prevent future dates
            if invoice_date > timezone.now().date():
                raise forms.ValidationError("Invoice date cannot be in the future.")
            
            # Optional: Prevent dates too far in the past
            # if invoice_date < timezone.now().date() - timezone.timedelta(days=365*2):
            #     raise forms.ValidationError("Invoice date cannot be older than 2 years.")
        
        return invoice_date
    
    def clean_person(self):
        person = self.cleaned_data.get('person')
        
        if person:
            # Ensure person belongs to category 3
            if person.category_id != 3:
                raise forms.ValidationError("Selected person must belong to category 3.")
        
        return person
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Cross-field validation example
        invoice_date = cleaned_data.get('invoice_date')
        delivery_by = cleaned_data.get('delivery_by')
        
        # Example: If delivery_by is provided, ensure it's not just whitespace
        if delivery_by:
            delivery_by = delivery_by.strip()
            if not delivery_by:
                self.add_error('delivery_by', 'Delivery name cannot be empty if provided.')
            cleaned_data['delivery_by'] = delivery_by
        
        return cleaned_data        
    
# ========================
# New Form for ProductReceived
# ========================    
    
from django import forms
from django.utils import timezone
from .models import ProductReceived, CompanyReceivedInvoice
from product.models import Product, ProductCompany

class ProductReceivedForm(forms.ModelForm):
    class Meta:
        model = ProductReceived
        fields = ['receive_date', 'invoice', 'product', 'product_quantity', 'note']
        exclude = ('com_id',)  # com_id will be set in view
        widgets = {
            'receive_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'invoice': forms.Select(attrs={'class': 'form-control select2'}),
            'product': forms.Select(attrs={'class': 'form-control select2'}),
            'product_quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        # extra kwargs pop করে parent class-এ না পাঠানো
        self.user_com = kwargs.pop('user_com', None)
        self.user_emp = kwargs.pop('user_emp', None)
        super().__init__(*args, **kwargs)

        # Required field indicator
        for field_name in ['receive_date', 'invoice', 'product', 'product_quantity']:
            self.fields[field_name].widget.attrs['required'] = 'required'
            self.fields[field_name].label = f"{self.fields[field_name].label} *"

        # Default receive date
        if not self.instance.pk:
            self.fields['receive_date'].initial = timezone.now().date()

        # Filter products by company
        if self.user_com:
            self.fields['product'].queryset = Product.objects.filter(
                com_id=self.user_com,
                status='ON'
            ).order_by('product_name')
        else:
            self.fields['product'].queryset = Product.objects.none()

        # Filter invoices by company & employee
        if self.user_com and self.user_emp:
            product_companies = ProductCompany.objects.filter(com_id=self.user_com)
            self.fields['invoice'].queryset = CompanyReceivedInvoice.objects.filter(
                product_company__in=product_companies,
                received_by=self.user_emp
            ).order_by('-invoice_date')
        else:
            self.fields['invoice'].queryset = CompanyReceivedInvoice.objects.none()

    # -----------------------------
    # Field level validations
    # -----------------------------
    def clean_receive_date(self):
        receive_date = self.cleaned_data.get('receive_date')
        invoice = self.cleaned_data.get('invoice')

        if receive_date:
            if receive_date > timezone.now().date():
                raise forms.ValidationError("Receive date cannot be in the future.")

            if invoice and receive_date < invoice.invoice_date:
                raise forms.ValidationError(
                    f"Receive date cannot be before invoice date ({invoice.invoice_date})."
                )
        return receive_date

    def clean_product_quantity(self):
        quantity = self.cleaned_data.get('product_quantity')
        if quantity is not None and quantity <= 0:
            raise forms.ValidationError("Quantity must be greater than 0.")
        return quantity

    # -----------------------------
    # Cross-field validation
    # -----------------------------
    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        invoice = cleaned_data.get('invoice')

        # Ensure invoice belongs to user's company
        if invoice and self.user_com:
            if invoice.product_company.com_id != self.user_com:
                self.add_error('invoice', 'Selected invoice does not belong to your company.')

        # Prevent duplicate receipts
        if all([product, invoice, self.user_com, cleaned_data.get('receive_date')]):
            qs = ProductReceived.objects.filter(
                product=product,
                com_id=self.user_com,
                invoice=invoice,
                receive_date=cleaned_data['receive_date']
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error(None, 'A receipt for this product with the same invoice and date already exists.')

        return cleaned_data


            



#====================================
# New Form for CompanyReceivedInvoice 
# ==================================
          
from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import CompanyReceivedInvoice
from product.models import ProductCompany
import datetime

class CompanyReceivedInvoiceForm(forms.ModelForm):
    class Meta:
        model = CompanyReceivedInvoice
        fields = ['product_company', 'invoice_no', 'invoice_date', 'received_by']
        widgets = {
            'product_company': forms.Select(attrs={
                'class': 'form-control select2',
                'placeholder': 'Select Product Company',
                'data-placeholder': 'Select a product company...',
            }),
            'invoice_no': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter invoice number',
                'autocomplete': 'off'
            }),
            'invoice_date': forms.DateInput(attrs={
                'class': 'form-control datepicker',
                'type': 'date',
                'placeholder': 'Select invoice date'
            }),
            'received_by': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter received by (optional)',
                'autocomplete': 'off'
            }),
        }
        labels = {
            'product_company': 'Product Company',
            'invoice_no': 'Invoice Number',
            'invoice_date': 'Invoice Date',
            'received_by': 'Received By',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Required field indicators
        for field_name in ['product_company', 'invoice_no', 'invoice_date']:
            self.fields[field_name].widget.attrs['required'] = 'required'
            self.fields[field_name].label = f'{self.fields[field_name].label} *'

        # Default invoice date to today for new records
        if not self.instance.pk:
            self.fields['invoice_date'].initial = timezone.localdate()

        # Order product companies by name
        self.fields['product_company'].queryset = ProductCompany.objects.all().order_by('name')

    def clean_invoice_date(self):
        invoice_date = self.cleaned_data.get('invoice_date')
        if invoice_date:
            # Ensure invoice_date is a date object
            if isinstance(invoice_date, datetime.datetime):
                invoice_date = invoice_date.date()

            today = timezone.localdate()

            if invoice_date > today:
                raise forms.ValidationError("Invoice date cannot be in the future.")

        return invoice_date

    def clean_invoice_no(self):
        invoice_no = self.cleaned_data.get('invoice_no')
        if invoice_no:
            invoice_no = invoice_no.strip().upper()
            qs = CompanyReceivedInvoice.objects.filter(invoice_no__iexact=invoice_no)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError(f"Invoice {invoice_no} already exists.")
        return invoice_no

    def clean_received_by(self):
        received_by = self.cleaned_data.get('received_by')
        if received_by:
            received_by = received_by.strip()
            if len(received_by) < 2:
                raise forms.ValidationError("Received by name is too short.")
            if len(received_by) > 255:
                raise forms.ValidationError("Received by name is too long.")
        return received_by

    def clean(self):
        cleaned_data = super().clean()
        product_company = cleaned_data.get('product_company')
        invoice_date = cleaned_data.get('invoice_date')

        if product_company and invoice_date:
            qs = CompanyReceivedInvoice.objects.filter(
                product_company=product_company,
                invoice_date=invoice_date
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                existing_invoice = qs.first()
                self.add_error(
                    'invoice_date',
                    f"This company already has an invoice ({existing_invoice.invoice_no}) "
                    f"for this date."
                )
        return cleaned_data


#========================
# New Form for CompanyReceivedInvoice
#========================

from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
import datetime

from .models import CompanyReceivedInvoice


class CompanyReceivedInvoiceForm(forms.ModelForm):

    class Meta:
        model = CompanyReceivedInvoice
        fields = [
            'product_company',
            'invoice_no',
            'invoice_date',
            
        ]

        widgets = {
            'product_company': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'invoice_no': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter Invoice Number'
                }
            ),
            'invoice_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),
            
        }

    def clean_invoice_date(self):
        """Extra safety validation at form level"""
        invoice_date = self.cleaned_data.get('invoice_date')

        if invoice_date:
            today = timezone.localdate()
            if invoice_date > today:
                raise ValidationError("Invoice date cannot be in the future.")

        return invoice_date

#========================
# New Form for CompanyDeliveryInvoice
#=======================
from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import CompanyDeliveryInvoice
from account.models import Landlord


class CompanyDeliveryInvoiceForm(forms.ModelForm):

    class Meta:
        model = CompanyDeliveryInvoice
        fields = [
            'person',
            'invoice_no',
            'invoice_date',
            # delivery_by এখানে নেই
        ]
        widgets = {
            'person': forms.Select(attrs={'class': 'form-control'}),
            'invoice_no': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Invoice Number'
            }),
            'invoice_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['person'].queryset = Landlord.objects.filter(category_id=3)

    def clean_invoice_date(self):
        invoice_date = self.cleaned_data.get('invoice_date')
        if invoice_date and invoice_date > timezone.now().date():
            raise ValidationError("Invoice date cannot be in the future")
        return invoice_date



# product/forms.py
from django import forms
from django.core.exceptions import ValidationError
from .models import ProductDelivery, Product, ProductStock

class ProductDeliveryForm(forms.ModelForm):
    class Meta:
        model = ProductDelivery
        fields = [
            'delivery_date', 'invoice', 'product', 'product_quantity', 'note'
        ]
        widgets = {
            'delivery_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'invoice': forms.Select(attrs={'class': 'form-control'}),
            'product': forms.Select(attrs={'class': 'form-control'}),
            'product_quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        self.user_com = kwargs.pop('user_com', None)  # passed from view
        self.invoice_instance = kwargs.pop('invoice', None)
        super().__init__(*args, **kwargs)

        if self.user_com:
            self.fields['product'].queryset = Product.objects.filter(com_id=self.user_com)

        if self.invoice_instance:
            self.fields['invoice'].initial = self.invoice_instance
            self.fields['invoice'].disabled = True

    def clean_product_quantity(self):
        qty = self.cleaned_data.get('product_quantity')
        if qty is None or qty <= 0:
            raise ValidationError("Product quantity must be greater than 0")
        return qty

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        qty = cleaned_data.get('product_quantity')

        if not product or not qty or not self.user_com:
            return cleaned_data

        # Validate stock availability
        from .models import ProductStock

        try:
            stock = ProductStock.objects.get(product=product, com_id=self.user_com)
        except ProductStock.DoesNotExist:
            raise ValidationError("No stock record found for this product")

        if stock.closing_stock < qty:
            raise ValidationError(f"Insufficient stock. Available: {stock.closing_stock}")

        return cleaned_data
