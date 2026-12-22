from django.contrib import admin
from .models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'gender', 'dob', 'city', 'phone', 'diagnosis')
    search_fields = ('full_name', 'city', 'diagnosis')
    list_filter = ('gender', 'city')