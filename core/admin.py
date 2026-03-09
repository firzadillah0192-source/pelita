from django.contrib import admin
from .models import (
    SourceFolder, ContentSource, StudySession, DailyProgress, UserProfile,
    ChatFlowStep, ChatFlowOption, SupportTicket, SupportMessage
)

@admin.register(SourceFolder)
class SourceFolderAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'icon', 'color', 'order', 'created_at')
    list_filter = ('user',)
    search_fields = ('name',)

@admin.register(ContentSource)
class ContentSourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'folder', 'source_type', 'last_synced', 'created_at')
    list_filter = ('source_type', 'user', 'folder')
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

class ChatFlowOptionInline(admin.TabularInline):
    model = ChatFlowOption
    extra = 1
    fk_name = 'step'

@admin.register(ChatFlowStep)
class ChatFlowStepAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_start', 'is_form')
    list_filter = ('is_start', 'is_form')
    search_fields = ('title', 'bot_message')
    inlines = [ChatFlowOptionInline]

class SupportMessageInline(admin.TabularInline):
    model = SupportMessage
    extra = 1

@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'email', 'issue')
    inlines = [SupportMessageInline]

