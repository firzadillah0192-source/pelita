"""
Flashcard URL configuration
"""
from django.urls import path
from . import views

app_name = 'flashcards'

urlpatterns = [
    path('', views.deck_list, name='list'),
    path('reorder/', views.deck_reorder, name='deck_reorder'),
    path('move-folder/', views.deck_move_folder, name='deck_move_folder'),
    path('create/', views.deck_create, name='deck_create'),
    path('deck/<int:pk>/', views.deck_detail, name='deck_detail'),
    path('deck/<int:pk>/study/', views.deck_study, name='study'),
    path('deck/<int:pk>/edit/', views.deck_edit, name='deck_edit'),
    path('deck/<int:pk>/delete/', views.deck_delete, name='deck_delete'),
    path('deck/<int:deck_pk>/add-card/', views.card_add, name='card_add'),
    path('card/<int:pk>/review/', views.card_review, name='card_review'),
    path('card/<int:pk>/edit/', views.card_edit, name='card_edit'),
    path('card/<int:pk>/delete/', views.card_delete, name='card_delete'),
    path('generate/<int:source_pk>/', views.generate_cards, name='generate'),
]
