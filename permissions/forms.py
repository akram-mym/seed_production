
#permissions/forms.py

from django import forms
from django.contrib.auth.models import Group


class GroupForm(forms.ModelForm):

    class Meta:
        model = Group
        fields = ['name']

        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter Group Name'
                }
            )
        }
        
from django import forms
from django.contrib.auth.models import Group
from .models import RoleGroup

class RoleGroupForm(forms.ModelForm):
    class Meta:
        model = RoleGroup
        fields = ['django_group', 'display_name', 'description', 'priority', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'display_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter display name'}),
            'priority': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'django_group': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'django_group': 'Django Group',
            'display_name': 'Display Name',
            'description': 'Description',
            'priority': 'Priority',
            'is_active': 'Active',
        }
        help_texts = {
            'display_name': 'A unique name for this role group',
            'priority': 'Higher priority = More important (0 = lowest)',
        }

    def clean_display_name(self):
        display_name = self.cleaned_data.get('display_name')
        if RoleGroup.objects.filter(display_name=display_name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('A role group with this display name already exists.')
        return display_name