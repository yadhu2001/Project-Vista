from django import forms
from .models import Student, School


class StudentForm(forms.ModelForm):
    # ✅ Optional input (not part of Student model)
    school_code = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "Enter School Code (optional)"
        })
    )

    class Meta:
        model = Student
        fields = ["name", "primary_number", "secondary_number", "district", "school"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Optional placeholders for better UI
        self.fields["name"].widget.attrs.update({"placeholder": "Enter your name"})
        self.fields["primary_number"].widget.attrs.update({"placeholder": "Primary number"})
        self.fields["secondary_number"].widget.attrs.update({"placeholder": "Secondary number"})

        # Start with empty school list until district selected
        self.fields["school"].queryset = School.objects.none()

        # Populate schools based on selected district
        if "district" in self.data:
            try:
                district_id = int(self.data.get("district"))
                self.fields["school"].queryset = School.objects.filter(district_id=district_id)
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and self.instance.district:
            # When editing existing student, show schools for saved district
            self.fields["school"].queryset = School.objects.filter(district=self.instance.district)


class UploadFileForm(forms.Form):
    file = forms.FileField()

