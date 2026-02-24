from django.contrib import admin
from .models import Deck, Card, CardReview

@admin.register(Deck)
class DeckAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'source', 'created_at')
    list_filter = ('user',)
    search_fields = ('name',)

@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ('front', 'deck', 'next_review', 'review_count')
    list_filter = ('deck__user', 'deck')
    search_fields = ('front', 'back')

@admin.register(CardReview)
class CardReviewAdmin(admin.ModelAdmin):
    list_display = ('card', 'quality', 'reviewed_at', 'response_time_ms')
    list_filter = ('quality', 'reviewed_at')
