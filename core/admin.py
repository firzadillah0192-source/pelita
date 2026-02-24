from django.contrib import admin
from .models import ContentSource, StudySession, DailyProgress, UserProfile

@admin.register(ContentSource)
class ContentSourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'source_type', 'last_synced', 'created_at')
    list_filter = ('source_type', 'user')
    search_fields = ('name', 'external_id')

@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'session_type', 'started_at', 'duration_minutes', 'cards_reviewed', 'cards_correct')
    list_filter = ('session_type', 'user')

@admin.register(DailyProgress)
class DailyProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'cards_studied', 'quizzes_taken', 'streak_day')
    list_filter = ('user', 'date')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'tier', 'assigned_reviewer', 'last_activity')
    list_filter = ('tier', 'assigned_reviewer')
    search_fields = ('user__username', 'user__email')
