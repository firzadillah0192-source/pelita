from django.contrib import admin
from .models import Quiz, Question, QuestionOption, QuizAttempt, QuizAnswer

class QuestionOptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 3

@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'difficulty', 'created_at')
    list_filter = ('difficulty', 'user')
    search_fields = ('title',)

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('question_text', 'quiz', 'question_type', 'order')
    list_filter = ('question_type', 'quiz__user', 'quiz')
    inlines = [QuestionOptionInline]

@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('quiz', 'user', 'score', 'started_at', 'completed_at')
    list_filter = ('quiz', 'user')

@admin.register(QuizAnswer)
class QuizAnswerAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'question', 'is_correct', 'answered_at')
    list_filter = ('is_correct',)
