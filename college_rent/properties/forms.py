from django import forms
from .models import Property, PropertyImage

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = [
            'college', 'title', 'property_type', 'gender_preference', 'rent', 'deposit', 'contact_number',
            'address', 'food_type', 'total_spaces', 'latitude', 'longitude', 'amenities', 'is_available'
        ]
        widgets = {
            'college': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sunny PG near College'}),
            'property_type': forms.Select(attrs={'class': 'form-select'}),
            'gender_preference': forms.Select(attrs={'class': 'form-select'}),
            'rent': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Monthly rent in INR'}),
            'deposit': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Security deposit in INR'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Owner Contact Number'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Full address'}),
            'food_type': forms.Select(attrs={'class': 'form-select'}),
            'total_spaces': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Total beds/rooms available'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'amenities': forms.SelectMultiple(attrs={'class': 'form-select'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }

class PropertyImageForm(forms.ModelForm):
    class Meta:
        model = PropertyImage
        fields = ['image']
        widgets = {
            'image': MultipleFileInput(attrs={'class': 'form-control', 'multiple': True})
        }
