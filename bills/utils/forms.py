# bills/forms.py
from django import forms
from account.models import Landlord, Byear

CATAGORY_ID = 3  # ল্যান্ডলর্ডের জন্য নির্দিষ্ট ক্যাটাগরি আইডি

class BillAnalysisForm(forms.Form):
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'শুরুর তারিখ'
        })
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'শেষের তারিখ'
        })
    )
    
    landlord = forms.ModelChoiceField(
        queryset=Landlord.objects.filter(catagory_id=CATAGORY_ID).order_by('FName'),
        required=False,
        empty_label="সব ল্যান্ডলর্ড",
        widget=forms.Select(attrs={'class': 'form-select'}),
        to_field_name='LLordID'  # ✅ এই লাইনটি যোগ করা হয়েছে
    )
    
    byear = forms.ModelChoiceField(
        queryset=Byear.objects.all().order_by('-byear'),
        required=False,
        empty_label="সব অর্থবছর",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    chart_type = forms.ChoiceField(
        choices=[
            ('line', 'লাইন চার্ট'),
            ('bar', 'বার চার্ট'),
            ('stack', 'স্ট্যাকড চার্ট'),
        ],
        initial='line',
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )