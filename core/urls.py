"""
Core URL configuration for PELITA
"""
from django.urls import path
from . import views, views_admin

app_name = 'core'

urlpatterns = [
    path('', views.dashboard, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Admin
    path('manage/users/', views_admin.admin_user_list, name='admin_user_list'),
    path('manage/users/create/', views_admin.admin_user_create, name='admin_user_create'),
    path('manage/users/<int:user_id>/edit/', views_admin.admin_user_edit, name='admin_user_edit'),
    path('select-role/', views.select_role, name='select_role'),
    path('switch-role/', views.switch_role, name='switch_role'),
    path('dashboard/student/<int:student_id>/', views.student_detail, name='student_detail'),
    path('dashboard/students/', views.student_list, name='student_list'),
    path('sources/', views.source_list, name='source_list'),
    path('source/add/', views.source_add, name='source_add'),
    path('sources/<int:pk>/', views.source_detail, name='source_detail'),
    path('sources/<int:pk>/sync/', views.source_sync, name='source_sync'),
    path('sources/<int:pk>/delete/', views.source_delete, name='source_delete'),
    path('sources/<int:pk>/edit/', views.source_edit, name='source_edit'),
    path('sources/reorder/', views.source_reorder, name='source_reorder'),
    
    
    # Reviewer Routes
    path('student/<int:user_id>/', views.student_detail, name='student_detail'),
    
    # AJAX
]
