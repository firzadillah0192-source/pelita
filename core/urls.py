"""
Core URL configuration for PELITA
"""
from django.urls import path
from . import views, views_admin, views_support

app_name = 'core'

urlpatterns = [
    path('', views.dashboard, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile_settings, name='profile_settings'),
    path('accounts/register/', views.register, name='register'),
    path('accounts/activate/<uidb64>/<token>/', views.activate, name='activate'),
    
    # Admin
    path('manage/users/', views_admin.admin_user_list, name='admin_user_list'),
    path('manage/users/create/', views_admin.admin_user_create, name='admin_user_create'),
    path('manage/users/<int:user_id>/edit/', views_admin.admin_user_edit, name='admin_user_edit'),
    path('manage/users/<int:user_id>/approve/', views_admin.admin_approve_user, name='admin_approve_user'),
    path('manage/users/<int:user_id>/delete/', views_admin.admin_user_delete, name='admin_user_delete'),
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
    path('sources/move-folder/', views.source_move_folder, name='source_move_folder'),
    
    # Folders
    path('folders/create/', views.folder_create, name='folder_create'),
    path('folders/<int:pk>/edit/', views.folder_edit, name='folder_edit'),
    path('folders/<int:pk>/delete/', views.folder_delete, name='folder_delete'),
    
    
    # Reviewer Routes
    path('student/<int:user_id>/', views.student_detail, name='student_detail'),
    
    # AJAX / API for Support Chat
    path('api/support/flow/', views_support.get_chat_step, name='api_support_flow_start'),
    path('api/support/flow/<int:step_id>/', views_support.get_chat_step, name='api_support_flow'),
    path('api/support/submit/', views_support.submit_ticket, name='api_support_submit'),
    path('api/support/my-tickets/', views_support.get_user_tickets, name='api_support_my_tickets'),
    path('api/support/ticket/<int:ticket_id>/', views_support.manage_ticket_chat, name='api_support_ticket_chat'),
    
    # Admin Support UI
    path('manage/support/', views_admin.admin_support_list, name='admin_support_list'),
    path('manage/support/<int:ticket_id>/', views_admin.admin_support_detail, name='admin_support_detail'),
    path('manage/chatbot/', views_admin.chatbot_flow_builder, name='admin_chatbot_builder'),
    path('manage/chatbot/api/', views_admin.chatbot_flow_api, name='admin_chatbot_api'),
]
