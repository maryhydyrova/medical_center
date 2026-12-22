import time
from datetime import date, timedelta
from django.core.exceptions import ValidationError
from django.test import TestCase
from .models import Patient
from .office_utils import generate_excel_report, generate_word_report
from .validators import (
    format_phone_standard,
    mask_phone_number,
    validate_belarus_phone,
    validate_birth_date_logic,
    validate_cyrillic_text,
)

class MedicalCenterUnitTests(TestCase):
    """Модульные тесты бизнес-логики, валидации, исключений и производительности."""

    @classmethod
    def setUpClass(cls):
        """Вызывается один раз перед запуском всех тестов класса."""
        super().setUpClass()
        cls.local_city = 'Минск'

    @classmethod
    def tearDownClass(cls):
        """Вызывается один раз после завершения всех тестов класса."""
        super().tearDownClass()

    def setUp(self):
        """Вызывается перед каждым тестовым методом: создаёт тестовых пациентов."""
        self.patient_minsk = Patient.objects.create(
            full_name='Табуреткин Сократ Куприянович',
            gender='мужской',
            dob=date(1990, 5, 15),
            city='Минск',
            phone='+375 (29) 123-45-67',
            diagnosis='Синдром нейросетки'
        )
        self.patient_brest = Patient.objects.create(
            full_name='Кофеманко Эсмеральда Прокофьевна',
            gender='женский',
            dob=date(1985, 10, 20),
            city='Могилёв',
            phone='+375 (44) 987-65-43',
            diagnosis='Недокофеиноз'
        )

    def tearDown(self):
        """Вызывается после каждого тестового метода."""
        Patient.objects.all().delete()

    # 1. Тесты основной бизнес-логики модели
    def test_non_local_detection(self):
        self.assertFalse(self.patient_minsk.is_non_local(self.local_city))
        self.assertTrue(self.patient_brest.is_non_local(self.local_city))

    def test_age_calculation(self):
        expected_age = date.today().year - 1990 - (
            (date.today().month, date.today().day) < (5, 15)
        )
        self.assertEqual(self.patient_minsk.calculate_age(), expected_age)

    # 2. Тесты регулярных выражений (форматирование и маскирование)
    def test_phone_formatting_and_masking(self):
        formatted = format_phone_standard('80291234567')
        self.assertEqual(formatted, '+375 (29) 123-45-67')
        self.assertEqual(mask_phone_number(formatted), '+375 (29) ***-**-67')

    # 3. Тесты исключительных ситуаций (ValidationError)
    def test_invalid_cyrillic_raises_exception(self):
        with self.assertRaises(ValidationError):
            validate_cyrillic_text('Taburetkin123')

    def test_invalid_phone_raises_exception(self):
        with self.assertRaises(ValidationError):
            validate_belarus_phone('12345')

    def test_future_birth_date_raises_exception(self):
        future_date = date.today() + timedelta(days=10)
        with self.assertRaises(ValidationError):
            validate_birth_date_logic(future_date)

    # 4. Тест временных интервалов (производительность генерации отчётов)
    def test_report_generation_time_interval(self):
        patients = list(Patient.objects.all())
        start_time = time.perf_counter()

        excel_io = generate_excel_report(patients, 'Тестовый отчёт', is_staff=True)
        word_io = generate_word_report(patients, 'Тестовый отчёт', is_staff=False)

        elapsed = time.perf_counter() - start_time
        self.assertTrue(len(excel_io.getvalue()) > 0)
        self.assertTrue(len(word_io.getvalue()) > 0)
        # Проверяем, что генерация обоих отчётов укладывается в 1.0 секунду
        self.assertLess(elapsed, 1.0, f'Слишком долгая генерация отчётов: {elapsed:.3f} сек')