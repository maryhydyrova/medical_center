import logging
import time
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from .forms import PatientForm
from .models import Patient
from .office_utils import (
    generate_excel_report,
    generate_word_report,
    import_patients_from_excel,
)

app_logger = logging.getLogger('patients')
audit_logger = logging.getLogger('AUDIT')

def _get_filtered_patients(request):
    """Вспомогательная функция фильтрации (используется и на странице, и при экспорте)."""
    patients = list(Patient.objects.all())
    filter_type = request.GET.get('filter', 'all')
    age_limit = request.GET.get('age', '').strip()
    target_diagnosis = request.GET.get('diagnosis', '').strip()
    title = 'Все пациенты'

    if filter_type == 'non_local':
        patients = [p for p in patients if p.is_non_local('Минск')]
        title = 'Иногородние пациенты (не из г. Минск)'
    elif filter_type == 'age_diagnosis':
        if age_limit.isdigit() and target_diagnosis:
            age_val = int(age_limit)
            patients = [
                p for p in patients
                if p.calculate_age() > age_val and p.diagnosis.lower() == target_diagnosis.lower()
            ]
            title = f'Пациенты старше {age_val} лет с диагнозом «{target_diagnosis}»'
        else:
            messages.warning(request, 'Для поиска укажите корректный возраст (число) и диагноз.')
            app_logger.warning(f'Некорректные параметры поиска от пользователя {request.user.username}')

    return patients, title, filter_type, age_limit, target_diagnosis

@login_required
def patient_list(request):
    patients, title, filter_type, age_limit, target_diagnosis = _get_filtered_patients(request)

    total_count = len(patients)
    if total_count > 0:
        ages = [p.calculate_age() for p in patients]
        avg_age = round(sum(ages) / total_count, 1)
        max_age = max(ages)
        non_local_count = sum(1 for p in patients if p.is_non_local('Минск'))
    else:
        avg_age = 0
        max_age = 0
        non_local_count = 0

    context = {
        'patients': patients,
        'title': title,
        'filter_type': filter_type,
        'age_limit': age_limit,
        'target_diagnosis': target_diagnosis,
        'stats': {
            'total': total_count,
            'avg_age': avg_age,
            'max_age': max_age,
            'non_local': non_local_count,
        }
    }
    return render(request, 'patients/patient_list.html', context)

@login_required
def add_patient(request):
    if not request.user.is_staff:
        audit_logger.warning(f'Пользователь: {request.user.username} | Действие: Попытка добавления пациента | Статус: ДОСТУП ЗАПРЕЩЁН')
        messages.error(request, 'Доступ запрещён. Добавлять пациентов может только администратор.')
        return redirect('patient_list')

    if request.method == 'POST':
        form = PatientForm(request.POST)
        if form.is_valid():
            patient = form.save()
            # Логируем только ФИО без телефона и личных данных согласно правилам безопасности
            audit_logger.info(f'Пользователь: {request.user.username} | Действие: Добавлен пациент «{patient.full_name}» | Статус: УСПЕШНО')
            messages.success(request, 'Пациент успешно добавлен.')
            return redirect('patient_list')
        else:
            app_logger.warning(f'Ошибка валидации при добавлении пациента пользователем {request.user.username}')
    else:
        form = PatientForm()

    return render(request, 'patients/add_patient.html', {'form': form})

@login_required
def export_excel(request):
    start_time = time.perf_counter()
    patients, title, _, _, _ = _get_filtered_patients(request)
    excel_file = generate_excel_report(patients, title, request.user.is_staff)
    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

    app_logger.info(f'Экспорт в Excel выполнен за {duration_ms} мс (записей: {len(patients)})')
    audit_logger.info(f'Пользователь: {request.user.username} | Действие: Экспорт отчёта в Excel ({len(patients)} зап.) | Статус: УСПЕШНО')

    response = HttpResponse(
        excel_file.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="patients_report.xlsx"'
    return response

@login_required
def export_word(request):
    start_time = time.perf_counter()
    patients, title, _, _, _ = _get_filtered_patients(request)
    word_file = generate_word_report(patients, title, request.user.is_staff)
    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

    app_logger.info(f'Экспорт в Word выполнен за {duration_ms} мс (записей: {len(patients)})')
    audit_logger.info(f'Пользователь: {request.user.username} | Действие: Экспорт отчёта в Word ({len(patients)} зап.) | Статус: УСПЕШНО')

    response = HttpResponse(
        word_file.read(),
        content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    )
    response['Content-Disposition'] = 'attachment; filename="patients_report.docx"'
    return response

@login_required
def import_excel(request):
    if not request.user.is_staff:
        audit_logger.warning(f'Пользователь: {request.user.username} | Действие: Попытка импорта Excel | Статус: ДОСТУП ЗАПРЕЩЁН')
        messages.error(request, 'Импорт данных доступен только администратору.')
        return redirect('patient_list')

    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        if not excel_file.name.endswith('.xlsx'):
            app_logger.error(f'Неверный формат файла при импорте: {excel_file.name}')
            messages.error(request, 'Пожалуйста, загрузите файл в формате .xlsx')
            return redirect('patient_list')

        start_time = time.perf_counter()
        added_count, errors = import_patients_from_excel(excel_file)
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        app_logger.info(f'Импорт из Excel завершён за {duration_ms} мс (добавлено: {added_count}, ошибок: {len(errors)})')
        audit_logger.info(f'Пользователь: {request.user.username} | Действие: Импорт из файла {excel_file.name} (+{added_count} зап.) | Статус: УСПЕШНО')

        if added_count:
            messages.success(request, f'Успешно импортировано пациентов из Excel: {added_count}.')
        for err in errors:
            app_logger.warning(f'Ошибка строки при импорте Excel: {err}')
            messages.warning(request, err)

    return redirect('patient_list')