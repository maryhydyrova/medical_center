from django import forms
from .models import Patient
from .validators import (
    format_phone_standard,
    validate_belarus_phone,
    validate_birth_date_logic,
    validate_cyrillic_text,
)

class PatientForm(forms.ModelForm):
    full_name = forms.CharField(
        label='Ф.И.О. пациента',
        validators=[validate_cyrillic_text],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': ''})
    )

    dob = forms.DateField(
        label='Дата рождения',
        input_formats=['%d.%m.%Y', '%Y-%m-%d'],
        validators=[validate_birth_date_logic],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'dd.mm.yyyy '
        }),
        error_messages={
            'invalid': 'Неправильный формат даты рождения. Используйте формат dd.mm.yyyy.'
        }
    )

    city = forms.CharField(
        label='Город проживания',
        validators=[validate_cyrillic_text],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': ''})
    )

    phone = forms.CharField(
        label='Контактный телефон',
        validators=[validate_belarus_phone],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+375291234567 или 80291234567'
        })
    )

    class Meta:
        model = Patient
        fields = ['full_name', 'gender', 'dob', 'city', 'phone', 'diagnosis']
        widgets = {
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'diagnosis': forms.TextInput(attrs={'class': 'form-control', 'placeholder': ''}),
        }

    def clean_phone(self):
        # Автоматически приводим телефон к единому формату перед сохранением
        raw_phone = self.cleaned_data['phone']
        return format_phone_standard(raw_phone)

    def clean_diagnosis(self):
        # Ручная проверка: диагноз не должен состоять из пробелов или быть короче 2 букв
        diagnosis = self.cleaned_data['diagnosis'].strip()
        if len(diagnosis) < 2:
            raise forms.ValidationError('Диагноз должен содержать минимум 2 символа.')
        return diagnosis