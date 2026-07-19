
from django import forms
from .models import Zilla

class ZillaForm(forms.ModelForm):
    class Meta:
        model = Zilla
        fields = ['name']  # Remove zilla_code from fields
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter zilla name',
                'autofocus': True
            }),
        }
        labels = {
            'name': 'Zilla Name'
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If editing, show the zilla_code as read-only display
        if self.instance and self.instance.zilla_code:
            self.fields['zilla_code_display'] = forms.CharField(
                initial=self.instance.zilla_code,
                label='Zilla Code',
                widget=forms.TextInput(attrs={
                    'class': 'form-control',
                    'readonly': True,
                    'disabled': True
                }),
                required=False
            )
            
#========================
# Model Form Upazila
#=======================            
from django import forms
from .models import Upazila, Zilla

class UpazilaForm(forms.ModelForm):
    class Meta:
        model = Upazila
        fields = ['name', 'zilla']  # name + FK to Zilla
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter upazila name',
                'autofocus': True
            }),
            'zilla': forms.Select(attrs={
                'class': 'form-select'
            }),
        }
        labels = {
            'name': 'Upazila Name',
            'zilla': 'Parent Zilla'
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Display read-only upa_code if editing
        if self.instance and self.instance.upa_code:
            self.fields['upa_code_display'] = forms.CharField(
                initial=self.instance.upa_code,
                label='Upazila Code',
                widget=forms.TextInput(attrs={
                    'class': 'form-control',
                    'readonly': True,
                    'disabled': True
                }),
                required=False
            )



#========================
# Model Form Farmer
#=======================            
 # forms.py
from django import forms
from .models import Farmer, Upazila

class FarmerForm(forms.ModelForm):
    upazila = forms.ModelChoiceField(
    queryset=Upazila.objects.none(),
    required=True,
    widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_upazila'})
)

    class Meta:
        model = Farmer
        fields = ['name','father_name', 'upazila', 'mobile', 'village']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'father_name': forms.TextInput(attrs={'class': 'form-control'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'village': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        zilla_code = kwargs.pop('zilla_code', None)
        super().__init__(*args, **kwargs)
        
        self.fields['upazila'].queryset = Upazila.objects.none()
        
        if zilla_code:
            self.fields['upazila'].queryset = Upazila.objects.filter(
                zilla__zilla_code=zilla_code
            )
        elif self.instance.pk and self.instance.upazila:
            self.fields['upazila'].queryset = Upazila.objects.filter(
                zilla=self.instance.upazila.zilla
            )
    def clean_name(self):
        return self.cleaned_data['name'].title()

    def clean_father_name(self):
        return self.cleaned_data['father_name'].title()
    def clean_village(self):
        return self.cleaned_data['village'].title()
            
           


                
from django import forms
from .models import FarmerProductDetail

# forms.py
from django import forms
from .models import FarmerProductDetail

from django import forms
from django.forms import inlineformset_factory
from .models import Farmer, FarmerProductDetail

class FarmerProductDetailForm(forms.ModelForm):
    com_id = forms.IntegerField(widget=forms.HiddenInput(), required=True)

    class Meta:
        model = FarmerProductDetail
        fields = ['com_id', 'farmer', 'crop_name', 'land_decimal', 'ps_time', 'yield_detail', 'note']
        widgets = {
            'farmer': forms.Select(attrs={'class': 'form-select'}),
            'crop_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Crop Name'}),
            'land_decimal': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'ps_time': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Sowing or Plantation time'}),
            'yield_detail': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'About Yield'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any Notes'}),
        }

FarmerProductFormSet = inlineformset_factory(
    Farmer,
    FarmerProductDetail,
    form=FarmerProductDetailForm,
    extra=1,
    can_delete=True
)



from django.forms import inlineformset_factory
from .models import Farmer, FarmerProductDetail,SeedDealer,SeedDealerDocument
        
FarmerProductFormSet = inlineformset_factory(
    Farmer,                       # parent model
    FarmerProductDetail,          # child model
    form=FarmerProductDetailForm, # your ModelForm
    extra=1,                      # number of empty forms to display
    can_delete=True               # allow deleting existing products
)

from django import forms
from .models import SeedDealer

class SeedDealerForm(forms.ModelForm):
    class Meta:
        model = SeedDealer
        fields = [            
            'proprietor',
            'institute_name',
            'upazila',
            'mobile',
            'mobile1',
            'location_bazar',
            'address',            
        ]

        widgets = {
            
            'proprietor': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Proprietor Name'
            }),
            'institute_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Institute Name'
            }),
            'upazila': forms.Select(attrs={
                'class': 'form-control'
            }),
            'mobile': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Mobile Number'
            }),
            'mobile1': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Alternate Mobile'
            }),
            'location_bazar': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Bazar Location'
            }),
            'address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Address'
            }),            
        }




from django import forms
from .models import SeedDealerDocument, SeedDealer

class SeedDealerDocumentForm(forms.ModelForm):
    class Meta:
        model = SeedDealerDocument
        fields = ['seed_dealer', 'doc_type', 'document_file']

        widgets = {
            'seed_dealer': forms.Select(attrs={'class': 'form-control'}),
            'doc_type': forms.Select(attrs={'class': 'form-control'}),
            'document_file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }
