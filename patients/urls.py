from django.urls import path
from . import views

urlpatterns = [
    path('', views.patient_list, name='patient_list'),
    path('add/', views.add_patient, name='add_patient'),
    path('export/excel/', views.export_excel, name='export_excel'),
    path('export/word/', views.export_word, name='export_word'),
    path('import/excel/', views.import_excel, name='import_excel'),
]