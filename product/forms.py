from django import forms
from .models import ProductCompany,Product


class ProductCompanyForm(forms.ModelForm):

    class Meta:
        model = ProductCompany

        # exclude auto / FK field
        exclude = ('com_id','prod_com_code')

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
                'class': 'form-select'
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

        # Set default status = ON for new records
        if not self.instance.pk:
            self.fields['status'].initial = 'ON'

    def clean_contact_number(self):
        contact_number = self.cleaned_data.get('contact_number')

        if contact_number:
            digits = ''.join(filter(str.isdigit, contact_number))

            if len(digits) < 10:
                raise forms.ValidationError(
                    "Please enter a valid contact number with at least 10 digits."
                )

        return contact_number

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if email:
            if self.instance.pk is None:
                # new record
                if ProductCompany.objects.filter(email=email).exists():
                    raise forms.ValidationError(
                        "This email is already registered with another company."
                    )
            else:
                # update record
                if ProductCompany.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError(
                        "This email is already registered with another company."
                    )

        return email
    
    
    
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['prod_com_code', 'product_name', 'product_type', 'status', 'describe']
        widgets = {
            'prod_com_code': forms.Select(attrs={'class': 'form-control'}),
            'product_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter product name'}),
            'product_type': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'describe': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter product description'}),
            
        }
        labels = {
            'prod_com_code': 'Product Company',
            'product_name': 'Product Name',
            'product_type': 'Product Type',
            'status': 'Status',
            'describe': 'Product Description',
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
        
        # Filter persons with catagory_id = 3
        self.fields['person'].queryset = Landlord.objects.filter(catagory_id=4)
        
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
            # Ensure person belongs to catagory 3
            if person.catagory_id != 4:
                raise forms.ValidationError("Selected person must belong to catagory 4.")
        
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
from decimal import Decimal, InvalidOperation

from .models import (
    ProductReceived,
    CompanyReceivedInvoice,
    Product,
    ProductCompany
)


class ProductReceivedForm(forms.ModelForm):

    class Meta:
        model = ProductReceived
        fields = [
            'receive_date',
            'invoice',
            'product',
            'product_unit_price',
            'product_quantity',
            'note'
        ]

        widgets = {
            'receive_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'invoice': forms.Select(attrs={
                'class': 'form-control select2'
            }),

            'product': forms.Select(attrs={
                'class': 'form-control select2'
            }),

            'product_quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01'
            }),

            'product_unit_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),

            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user_com = kwargs.pop('user_com', None)
        self.user_emp = kwargs.pop('user_emp', None)
        self.user_byear = kwargs.pop('user_byear', None)

        super().__init__(*args, **kwargs)

        for field in [
            'receive_date',
            'invoice',
            'product',
            'product_quantity',
            'product_unit_price'
        ]:
            self.fields[field].widget.attrs['required'] = 'required'
            if self.fields[field].label:
                self.fields[field].label = f"{self.fields[field].label} *"

        if not self.instance.pk:
            self.fields['receive_date'].initial = timezone.now().date()

        # Product queryset
        if self.user_com:
            self.fields['product'].queryset = Product.objects.filter(
                com_id=self.user_com,
                status='ON'
            ).order_by('product_name')
        else:
            self.fields['product'].queryset = Product.objects.none()

        # Invoice queryset
        if self.user_com and self.user_emp:

            product_companies = ProductCompany.objects.filter(
                com_id=self.user_com
            )

            qs = CompanyReceivedInvoice.objects.filter(
                product_company__in=product_companies,
                created_by=self.user_emp,
                bill_type='Credit'
            )

            if not self.instance.pk:
                qs = qs.filter(invoice_status='Pending')

            if self.instance.pk and self.instance.invoice:
                qs = qs | CompanyReceivedInvoice.objects.filter(
                    pk=self.instance.invoice.pk
                )

            self.fields['invoice'].queryset = qs.distinct().order_by('-invoice_date')

        else:
            self.fields['invoice'].queryset = CompanyReceivedInvoice.objects.none()

    # -----------------------------
    # Safe Decimal converter
    # -----------------------------
    def _to_decimal(self, value, field_name):
        if value in [None, '', ' ']:
            return Decimal('0')
        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise forms.ValidationError({
                field_name: "Invalid number format."
            })

    # -----------------------------
    # Receive date validation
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

    # -----------------------------
    # Quantity validation
    # -----------------------------
    def clean_product_quantity(self):
        quantity = self.cleaned_data.get('product_quantity')
        quantity = self._to_decimal(quantity, 'product_quantity')

        if quantity <= 0:
            raise forms.ValidationError("Quantity must be greater than 0.")

        return quantity

    # -----------------------------
    # Unit price validation
    # -----------------------------
    def clean_product_unit_price(self):
        price = self.cleaned_data.get('product_unit_price')
        price = self._to_decimal(price, 'product_unit_price')

        if price < 0:
            raise forms.ValidationError("Unit price cannot be negative.")

        return price

    # -----------------------------
    # Cross-field validation
    # -----------------------------
    def clean(self):
        cleaned_data = super().clean()

        product = cleaned_data.get('product')
        invoice = cleaned_data.get('invoice')
        receive_date = cleaned_data.get('receive_date')

        if invoice and self.user_com:
            if invoice.product_company.com_id != self.user_com:
                self.add_error(
                    'invoice',
                    'Selected invoice does not belong to your company.'
                )

        if all([product, invoice, receive_date, self.user_com]):
            qs = ProductReceived.objects.filter(
                product=product,
                invoice=invoice,
                receive_date=receive_date,
                com_id=self.user_com
            )

            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)

            if qs.exists():
                self.add_error(
                    None,
                    'A receipt with this product, invoice and date already exists.'
                )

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
        fields = '__all__'

        widgets = {
            'invoice': forms.Select(attrs={
                'id': 'id_invoice',
                'class': 'form-select'
            }),
            'product': forms.Select(attrs={
                'id': 'id_product',
                'class': 'form-select'
            }),
            'receive_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'product_quantity': forms.NumberInput(attrs={
                'class': 'form-control'
            }),
            'product_unit_price': forms.NumberInput(attrs={
                'class': 'form-control'
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Required field indicators
        for field_name in ['product_company', 'invoice_no', 'invoice_date', 'invoice_status', 'bill_type']:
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
                raise ValidationError("Invoice date cannot be in the future.")
        return invoice_date

    def clean_invoice_no(self):
        invoice_no = self.cleaned_data.get('invoice_no')
        if invoice_no:
            invoice_no = invoice_no.strip().upper()
            qs = CompanyReceivedInvoice.objects.filter(invoice_no__iexact=invoice_no)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError(f"Invoice {invoice_no} already exists.")
        return invoice_no

    def clean(self):
        cleaned_data = super().clean()
        product_company = cleaned_data.get('product_company')
        invoice_date = cleaned_data.get('invoice_date')

        # Ensure one invoice per company per date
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

# from django import forms
# from django.utils import timezone
# from django.core.exceptions import ValidationError
# import datetime

# from .models import CompanyReceivedInvoice


# class CompanyReceivedInvoiceForm(forms.ModelForm):

#     class Meta:
#         model = CompanyReceivedInvoice
#         fields = [
#             'product_company',
#             'invoice_no',
#             'invoice_date',
            
#         ]

#         widgets = {
#             'product_company': forms.Select(
#                 attrs={'class': 'form-select'}
#             ),
#             'invoice_no': forms.TextInput(
#                 attrs={
#                     'class': 'form-control',
#                     'placeholder': 'Enter Invoice Number'
#                 }
#             ),
#             'invoice_date': forms.DateInput(
#                 attrs={
#                     'class': 'form-control',
#                     'type': 'date'
#                 }
#             ),
            
#         }

#     def clean_invoice_date(self):
#         """Extra safety validation at form level"""
#         invoice_date = self.cleaned_data.get('invoice_date')

#         if invoice_date:
#             today = timezone.localdate()
#             if invoice_date > today:
#                 raise ValidationError("Invoice date cannot be in the future.")

#         return invoice_date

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
        self.fields['person'].queryset = Landlord.objects.filter(catagory_id=4)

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


# forms.py

from decimal import Decimal, InvalidOperation
from django import forms
from .models import ProductBill, ProductCompany, CompanyReceivedInvoice

class ProductBillCreditForm(forms.ModelForm):
    sfdate = forms.DateField(
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d')
    )

    pc_code = forms.ModelChoiceField(
        queryset=ProductCompany.objects.none(),
        required=True,
        empty_label="-- Select Product Company --",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    invoice = forms.ModelChoiceField(
        queryset=CompanyReceivedInvoice.objects.none(),
        required=True,
        empty_label="-- Select Invoice --",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    debt_bill = forms.DecimalField(
        initial=0,
        max_digits=18,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control','readonly': 'readonly'})
    )

    credit_bill = forms.DecimalField(
        initial=0,
        max_digits=18,
        decimal_places=2,
        min_value=0,        
        widget=forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control', })
    )

    Descr = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})
    )

    image = forms.ImageField(
        required=True,
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = ProductBill
        fields = ["sfdate", "pc_code", "invoice", "debt_bill", "credit_bill", "Descr", "image"]

    def __init__(self, *args, **kwargs):
        com_id = kwargs.pop('com_id', None)  # Company instance must be passed
        super().__init__(*args, **kwargs)

        # 🔹 ProductCompany dropdown filtered by company
        if com_id:
            self.fields['pc_code'].queryset = ProductCompany.objects.filter(com_id=com_id).order_by('name')
        else:
            self.fields['pc_code'].queryset = ProductCompany.objects.none()

        # 🔹 Invoice dropdown filtered by company
        if com_id:
            self.fields['invoice'].queryset = CompanyReceivedInvoice.objects.filter(
                product_company__com_id=com_id,
                invoice_status='Pending',
                bill_type='Debit'
            ).order_by('-invoice_no')
        else:
            self.fields['invoice'].queryset = CompanyReceivedInvoice.objects.none()

        # 🔹 Ensure selected invoice is always in queryset (for edit forms)
        if self.instance and self.instance.pk and self.instance.invoice:
            self.fields['invoice'].queryset = self.fields['invoice'].queryset | CompanyReceivedInvoice.objects.filter(
                pk=self.instance.invoice.pk
            )

    def clean_credit_bill(self):
        value = self.cleaned_data.get('credit_bill')
        return self._validate_decimal(value, "Credit bill")

    def clean_debt_bill(self):
        value = self.cleaned_data.get('debt_bill')
        return self._validate_decimal(value, "Debt bill")

    def _validate_decimal(self, value, label):
        """Reusable decimal validator."""
        try:
            return Decimal(value)
        except (InvalidOperation, TypeError):
            raise forms.ValidationError(f"{label} must be a decimal number.")