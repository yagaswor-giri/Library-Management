from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import User


# Step 1: Personal Info
class PersonalInfoForm(forms.ModelForm):
    
    class Meta:
        model = User
        fields = [
            "full_name",
            "student_id",
            "faculty",
        ]
        
        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Full Name"
                }
            ),
            "student_id": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Student ID"
                }
            ),
            "faculty": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Faculty"
                }
            ),
        }


# Step 2: Contact Details
class ContactDetailsForm(forms.ModelForm):
    
    class Meta:
        model = User
        fields = [
            "email",
            "phone_number",
        ]
        
        widgets = {
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Email address"
                }
            ),
            "phone_number": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Phone Number"
                }
            ),
        }


# Step 3: Documents
class DocumentsForm(forms.ModelForm):
    
    class Meta:
        model = User
        fields = [
            "citizenship_document",
            "id_card_photo",
        ]
        
        widgets = {
            "citizenship_document": forms.FileInput(
                attrs={
                    "class": "form-control",
                    "accept": ".pdf,.jpg,.jpeg,.png"
                }
            ),
            "id_card_photo": forms.FileInput(
                attrs={
                    "class": "form-control",
                    "accept": "image/*"
                }
            ),
        }


# Step 4: Password
class PasswordForm(forms.Form):

    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Password"
            }
        )
    )

    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Confirm Password"
            }
        )
    )
    
    def clean_password(self):
        password = self.cleaned_data["password"]
        try:
            validate_password(password)
        except ValidationError as e:
            raise forms.ValidationError(e.messages)
        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match")

        return cleaned_data



class UserLoginForm(forms.Form):
    
    login_field = forms.CharField(
        label="Email / Student ID / Username",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "email, student ID, or username"
            }
        )
    )
    
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Password"
            }
        )
    )
