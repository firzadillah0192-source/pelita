"""
Quiz URL configuration
"""
from django.urls import path
from . import views

app_name = 'quiz'

urlpatterns = [
    path('', views.quiz_list, name='list'),
    path('<int:pk>/', views.quiz_detail, name='detail'),
    path('<int:pk>/start/', views.quiz_start, name='start'),
    path('<int:pk>/delete/', views.quiz_delete, name='delete'),
    path('take/<int:attempt_pk>/', views.quiz_take, name='take'),
    path('submit/<int:attempt_pk>/', views.quiz_submit, name='submit'),
    path('result/<int:attempt_pk>/', views.quiz_result, name='result'),
    path('<int:pk>/edit/', views.quiz_edit, name='edit'),
    path('history/<int:pk>/delete/', views.attempt_delete, name='attempt_delete'),
    path('generate/', views.generate_quiz, name='generate'),
    path('generate/<int:source_pk>/', views.generate_quiz, name='generate_from_source'),
    path('reorder/', views.quiz_reorder, name='reorder'),
    path('move-folder/', views.quiz_move_folder, name='quiz_move_folder'),
]
