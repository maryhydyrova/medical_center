from datetime import date
from django.core.validators import RegexValidator
from django.db import models
from .validators import mask_phone_number

class Patient(models.Model):
    GENDER_CHOICES = [
        ('мужской', 'Мужской'),
        ('женский', 'Женский'),
    ]

    phone_validator = RegexValidator(
        regex=r'^\d+$',
        message='Неправильный формат телефона. В номере должны быть только цифры.'
    )

    full_name = models.CharField('Ф.И.О. пациента', max_length=200)
    gender = models.CharField('Пол', max_length=20, choices=GENDER_CHOICES)
    dob = models.DateField('Дата рождения')
    city = models.CharField('Город проживания', max_length=100)
    phone = models.CharField('Контактный телефон', max_length=20)
    diagnosis = models.CharField('Диагноз', max_length=255)

    def calculate_age(self):
        today = date.today()
        return today.year - self.dob.year - (
            (today.month, today.day) < (self.dob.month, self.dob.day)
        )

    def is_non_local(self, local_city='Минск'):
        return self.city.strip().lower() != local_city.lower()

    def get_masked_phone(self):
        return mask_phone_number(self.phone)

    def __str__(self):
        return f"{self.full_name} ({self.city})"

    class Meta:
        verbose_name = 'Пациент'
        verbose_name_plural = 'Пациенты'