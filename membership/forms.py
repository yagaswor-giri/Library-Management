from django import forms
from .models import Membership


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = [
            "transaction_id",
            "payment_screenshot",
        ]

        widgets = {
            "transaction_id": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter eSewa Transaction ID (optional)",
                }
            ),
            "payment_screenshot": forms.FileInput(
                attrs={
                    "class": "form-control",
                }
            ),
        }