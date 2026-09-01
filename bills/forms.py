# bills/forms.py
from django import forms
from account.models import Landlord, Byear

CATAGORY_ID = 3  # ল্যান্ডলর্ডের জন্য নির্দিষ্ট ক্যাটাগরি আইডি

class BillAnalysisForm(forms.Form):
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    landlord = forms.ModelChoiceField(
        queryset=Landlord.objects.filter(catagory_id=CATAGORY_ID).order_by('LName'),
        required=False,
        empty_label="সব ল্যান্ডলর্ড",
        to_field_name='LLordID',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    # ✅ byear - ModelChoiceField ব্যবহার করুন
    byear = forms.ModelChoiceField(
        queryset=Byear.objects.all().order_by('-byear'),  # সর্বশেষ বছর প্রথমে
        required=False,
        empty_label="বছর নির্বাচন করুন",
        to_field_name='byear',  # byear ফিল্ডটি primary key
        widget=forms.Select(attrs={'class': 'form-select'})
        )
    
    # ✅ chart_type - ChoiceField সঠিকভাবে কনফিগার করুন
    CHART_CHOICES = [
        ('line', 'লাইন'),
        ('bar', 'বার'),
        ('pie', 'পাই'),
    ]
    chart_type = forms.ChoiceField(
        choices=CHART_CHOICES,
        initial='line',
        required=False,  # ✅ required=False করুন
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )

# class BillAnalysisForm(forms.Form):
#     start_date = forms.DateField(
#         required=False,
#         widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
#     )
#     end_date = forms.DateField(
#         required=False,
#         widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
#     )
    
#     # ✅ Landlord ফিল্ড সঠিকভাবে কনফিগার করুন
#     landlord = forms.ModelChoiceField(
#         queryset=Landlord.objects.filter(catagory_id=CATAGORY_ID).order_by('LName'),
#         required=False,
#         empty_label="সব ল্যান্ডলর্ড",
#         widget=forms.Select(attrs={'class': 'form-select'})
#     )
    
#     byear = forms.IntegerField(
#         required=False,
#         widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Year'})
#     )
    
#     CHART_CHOICES = [
#         ('line', 'লাইন'),
#         ('bar', 'বার'),
#         ('pie', 'পাই'),
#     ]
#     chart_type = forms.ChoiceField(
#         choices=CHART_CHOICES,
#         initial='line',
#         widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
#     )    