
from django import forms
from .models import accModel


class accForm(forms.ModelForm):

    class Meta:

        model = accModel

        fields = [
            "enter_url"
        ]

        widgets = {

            "enter_url": forms.URLInput(

                attrs={

                    "class": "form-control",

                    "placeholder":
                    "https://www.example.com"

                }

            )

        }
