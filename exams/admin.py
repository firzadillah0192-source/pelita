from django.contrib import admin
from .models import Exam, ExamQuestion

class ExamQuestionInline(admin.TabularInline):
    model = ExamQuestion
    extra = 1

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'assignee', 'creator', 'status', 'score', 'assigned_at')
    list_filter = ('status', 'creator', 'assignee')
    search_fields = ('title', 'assignee__username')
    inlines = [ExamQuestionInline]
