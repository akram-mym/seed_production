from django import forms
from .models import Worker_Attendance


class WorkerAttendanceForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(attrs={
            "type": "date",
            "class": "form-control"
        })
    )

    class Meta:
        model = Worker_Attendance
        fields = [
            "worker",
            "date",
            "daily_salary",            
            "present",
            "block",
        ]
        widgets = {
            "worker": forms.Select(attrs={"class": "form-control"}),
            "daily_salary": forms.NumberInput(attrs={"class": "form-control", "step": "25"}),
            "present": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "block": forms.Select(attrs={"class": "form-control"}),
        }
    def clean(self):
        cleaned_data = super().clean()
        if self.instance.pk and self.instance.locked:
            raise forms.ValidationError(
                "This attendance record is locked and cannot be edited."
            )
        return cleaned_data
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["worker"].queryset = (
            self.fields["worker"].queryset.filter(category=6)
        )

