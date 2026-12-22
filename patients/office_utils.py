import io
from datetime import datetime
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from docx import Document
from docx.shared import Pt
from .models import Patient
from .validators import (
    format_phone_standard,
    validate_belarus_phone,
    validate_birth_date_logic,
    validate_cyrillic_text,
)

def generate_excel_report(patients, title, is_staff):
    """Формирует книгу Excel (.xlsx) со стилями, границами и закреплением шапки."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Пациенты"

    # Заголовок отчёта
    ws.merge_cells('A1:H1')
    ws['A1'] = title
    ws['A1'].font = Font(name='Arial', size=14, bold=True)
    ws['A1'].alignment = Alignment(horizontal='center')

    headers = ['№', 'Ф.И.О. пациента', 'Пол', 'Дата рождения', 'Возраст', 'Город', 'Телефон', 'Диагноз']
    ws.append([])  # Пустая строка 2
    ws.append(headers)  # Строка 3 — шапка таблицы

    header_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
    header_font = Font(name='Arial', size=11, bold=True, color='FFFFFF')
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border

    # Заполнение данными пациентов
    for idx, p in enumerate(patients, 1):
        phone_val = p.phone if is_staff else p.get_masked_phone()
        row_data = [
            idx,
            p.full_name,
            p.gender,
            p.dob.strftime('%d.%m.%Y'),
            p.calculate_age(),
            p.city,
            phone_val,
            p.diagnosis,
        ]
        ws.append(row_data)
        for col_num in range(1, 9):
            cell = ws.cell(row=idx + 3, column=col_num)
            cell.border = thin_border
            if col_num in (1, 4, 5):
                cell.alignment = Alignment(horizontal='center')

    # Закрепляем шапку таблицы (выше 4-й строки)
    ws.freeze_panes = 'A4'

    # Автоподбор ширины столбцов
    col_widths = [5, 32, 12, 16, 10, 18, 22, 25]
    for i, width in enumerate(col_widths, 1):
        col_letter = openpyxl.utils.get_column_letter(i)
        ws.column_dimensions[col_letter].width = width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output

def generate_word_report(patients, title, is_staff):
    """Формирует структурированный документ Word (.docx) со сводкой и таблицей."""
    doc = Document()

    # Заголовок документа (Уровень 0)
    doc.add_heading('Медицинский центр — Отчёт по пациентам', level=0)

    # Раздел 1: Сводная аналитика и нумерованный список
    doc.add_heading('1. Сводные показатели выборки', level=1)
    total_count = len(patients)
    non_local_count = sum(1 for p in patients if p.is_non_local('Минск'))

    p_intro = doc.add_paragraph(f'Критерий выборки: {title}. Основные статистические показатели:')
    p_intro.runs[0].font.size = Pt(11)

    stat_items = [
        f'Всего пациентов в отчёте: {total_count} чел.',
        f'Из них иногородних пациентов (не г. Минск): {non_local_count} чел.',
        f'Дата формирования документа: {datetime.now().strftime("%d.%m.%Y %H:%M")}.',
    ]
    for item in stat_items:
        doc.add_paragraph(item, style='List Number')

    # Раздел 2: Таблица пациентов
    doc.add_heading('2. Реестр пациентов', level=1)
    headers = ['№', 'Ф.И.О.', 'Пол', 'Дата рожд.', 'Возраст', 'Город', 'Телефон', 'Диагноз']
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'

    hdr_cells = table.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].text = h_text
        hdr_cells[i].paragraphs[0].runs[0].bold = True

    for idx, p in enumerate(patients, 1):
        row_cells = table.add_row().cells
        phone_val = p.phone if is_staff else p.get_masked_phone()
        values = [
            str(idx), p.full_name, p.gender, p.dob.strftime('%d.%m.%Y'),
            str(p.calculate_age()), p.city, phone_val, p.diagnosis
        ]
        for i, val in enumerate(values):
            row_cells[i].text = val

    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output

def import_patients_from_excel(excel_file):
    """Читает файл .xlsx, проверяет каждую строку валидаторами и сохраняет пациентов в БД."""
    wb = openpyxl.load_workbook(excel_file, data_only=True)
    ws = wb.active

    added_count = 0
    errors = []

    # Читаем со 2-й строки (1-я строка — заголовки столбцов)
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not any(row):
            continue  # Пропускаем пустые строки
        try:
            full_name = str(row[0] or '').strip()
            gender = str(row[1] or '').strip().lower()
            raw_dob = row[2]
            city = str(row[3] or '').strip()
            raw_phone = str(row[4] or '').strip()
            diagnosis = str(row[5] or '').strip()

            # Прогоняем через валидаторы из Лабораторной №2
            validate_cyrillic_text(full_name)
            validate_cyrillic_text(city)
            if gender not in ('мужской', 'женский'):
                raise ValueError('Пол должен быть «мужской» или «женский».')

            if isinstance(raw_dob, datetime):
                dob = raw_dob.date()
            else:
                dob = datetime.strptime(str(raw_dob).strip(), '%d.%m.%Y').date()
            validate_birth_date_logic(dob)

            validate_belarus_phone(raw_phone)
            formatted_phone = format_phone_standard(raw_phone)

            if len(diagnosis) < 2:
                raise ValueError('Диагноз должен содержать минимум 2 символа.')

            Patient.objects.create(
                full_name=full_name,
                gender=gender,
                dob=dob,
                city=city,
                phone=formatted_phone,
                diagnosis=diagnosis,
            )
            added_count += 1
        except Exception as e:
            errors.append(f'Строка {row_idx}: {e}')

    return added_count, errors