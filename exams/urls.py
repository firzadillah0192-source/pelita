from django.urls import path
from . import views

app_name = 'exams'

urlpatterns = [
    path('', views.exam_list, name='list'),
    path('create/', views.exam_create, name='create'),
    path('<int:pk>/', views.exam_detail, name='detail'),
    path('<int:pk>/start/', views.exam_take, name='start'),
    path('<int:pk>/take/', views.exam_take, name='take'),
    path('<int:pk>/submit/', views.exam_submit, name='submit'),
    path('<int:pk>/edit/', views.exam_edit, name='edit'),
    path('<int:pk>/delete/', views.exam_delete, name='delete'),
    path('<int:pk>/retake/', views.exam_retake, name='retake'),
    path('<int:pk>/heartbeat/', views.exam_heartbeat, name='heartbeat'),
]
