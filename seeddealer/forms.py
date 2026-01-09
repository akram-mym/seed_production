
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
from django import forms
from .models import Farmer

class FarmerForm(forms.ModelForm):
    class Meta:
        model = Farmer
        fields = ['name', 'upazila', 'mobile', 'mobile1', 'location_bazar', 'village']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Farmer Name', 'autofocus': True}),
            'upazila': forms.Select(attrs={'class': 'form-select'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'mobile1': forms.TextInput(attrs={'class': 'form-control'}),
            'location_bazar': forms.TextInput(attrs={'class': 'form-control'}),
            'village': forms.TextInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'name': 'Farmer Name',
            'upazila': 'Upazila',
            'mobile': 'Mobile',
            'mobile1': 'Alternate Mobile',
            'location_bazar': 'Bazar/Location',
            'village': 'Village'
        }
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Display read-only farmer_code if editing
            if self.instance and self.instance.farmer_code:
                self.fields['farmer_code_display'] = forms.CharField(
                    initial=self.instance.farmer_code,
                    label='Farmer Code',
                    widget=forms.TextInput(attrs={
                        'class': 'form-control',
                        'readonly': True,
                        'disabled': True
                    }),
                    required=False
                )
                
from django import forms
from .models import FarmerProductDetail

class FarmerProductDetailForm(forms.ModelForm):
    class Meta:
        model = FarmerProductDetail
        fields = ['farmer', 'crop_name', 'land_decimal', 'ps_time', 'yield_detail', 'note']
        # exclude com_id because we will set it in view
        widgets = {
            'farmer': forms.Select(attrs={'class': 'form-select'}),
            'crop_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Crop Name', 'autofocus': True}),
            'land_decimal': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'ps_time': forms.Textarea(attrs={'class': 'form-control','placeholder': 'Sowing or Plantation time', 'rows': 3}),
            'yield_detail': forms.Textarea(attrs={'class': 'form-control','placeholder': 'About Yield', 'rows': 3}),
            'note': forms.Textarea(attrs={'class': 'form-control','placeholder': 'About any notes', 'rows': 3}),
        }


from django.forms import inlineformset_factory
from .models import Farmer, FarmerProductDetail
        
FarmerProductFormSet = inlineformset_factory(
    Farmer,                       # parent model
    FarmerProductDetail,          # child model
    form=FarmerProductDetailForm, # your ModelForm
    extra=1,                      # number of empty forms to display
    can_delete=True               # allow deleting existing products
)        