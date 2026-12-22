import re
from datetime import date
from django.core.exceptions import ValidationError

# 1. RegEx — Модуль 2: Валидация формата строки
def validate_cyrillic_text(value):
    """Проверяет, что Ф.И.О. или город содержат только кириллицу, пробелы и дефисы."""
    pattern = r'^[А-ЯЁа-яё\s-]+$'
    if not re.match(pattern, value.strip()):
        raise ValidationError('Допускаются только русские буквы, пробелы и дефис.')


def validate_belarus_phone(value):
    """Проверяет белорусский номер телефона (+375... или 80...)."""
    # Убираем пробелы, скобки и дефисы перед проверкой шаблона
    cleaned = re.sub(r'[\s\(\)-]', '', value)
    pattern = r'^(\+375|80)(29|25|44|33|17)\d{7}$'
    if not re.match(pattern, cleaned):
        raise ValidationError(
            'Неверный формат телефона. Используйте +375XXXXXXXXX или 80XXXXXXXXX (коды 29, 25, 44, 33, 17).'
        )

# 2. RegEx — Модуль 3: Группы захвата и замены
def format_phone_standard(value):
    """Приводит номер телефона к единому формату +375 (XX) XXX-XX-XX через группы захвата."""
    cleaned = re.sub(r'[\s\(\)-]', '', value)
    pattern = r'^(?:\+375|80)(29|25|44|33|17)(\d{3})(\d{2})(\d{2})$'
    # Используем группы захвата \1, \2, \3, \4 для сборки единого шаблона
    formatted = re.sub(pattern, r'+375 (\1) \2-\3-\4', cleaned)
    return formatted

def mask_phone_number(phone):
    """Маскирует номер телефона для обычных пользователей вне зависимости от формата."""
    # Пробуем привести номер к единому виду +375 (XX) XXX-XX-XX
    formatted = format_phone_standard(phone)
    pattern = r'^(\+375 \(\d{2}\) )\d{3}-\d{2}(-\d{2})$'
    if re.match(pattern, formatted):
        return re.sub(pattern, r'\1***-**\2', formatted)
    # Если номер совсем нестандартный (например, короткий старый), маскируем всё кроме последних 2 цифр
    return re.sub(r'\d(?=\d{2})', '*', phone)

# 3. Валидация — Модуль 1: Ручные логические проверки
def validate_birth_date_logic(dob):
    """Проверяет смысловую корректность даты рождения (не в будущем, возраст <= 120 лет)."""
    today = date.today()
    if dob > today:
        raise ValidationError('Дата рождения не может быть в будущем.')

    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if age > 120:
        raise ValidationError('Возраст пациента не может превышать 120 лет.')