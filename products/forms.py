from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("title", "description", "tags")
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "tags": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "shoes, leather, summer"}
            ),
        }