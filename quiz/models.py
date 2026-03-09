"""
Quiz models for AI-generated assessments
"""
from django.db import models
from django.utils import timezone
from django.utils import timezone
from core.models import ContentSource
from django.contrib.auth.models import User


class Quiz(models.Model):
    """
    AI-generated quiz from content
    """
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]
    
    title = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    folder = models.ForeignKey('core.SourceFolder', on_delete=models.SET_NULL, null=True, blank=True, related_name='quizzes')
    source = models.ForeignKey(ContentSource, on_delete=models.SET_NULL, null=True, blank=True)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    description = models.TextField(blank=True)
    version = models.IntegerField(default=1, help_text="Current active version")
    time_limit_minutes = models.IntegerField(default=0, help_text="0 = no time limit")
    passing_score = models.FloatField(default=60.0, help_text="Percentage 0-100")
    created_at = models.DateTimeField(auto_now_add=True)
    order = models.IntegerField(default=0)  # Added field for reordering
    
    class Meta:
        ordering = ['order', '-created_at']  # Updated ordering
        verbose_name_plural = "Quizzes"
    
    def __str__(self):
        return self.title
    
    @property
    def total_questions(self):
        return self.questions.filter(version=self.version).count()


class Question(models.Model):
    """
    Individual quiz question
    """
    QUESTION_TYPES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('fill_blank', 'Fill in the Blank'),
    ]
    
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='multiple_choice')
    question_text = models.TextField()
    explanation = models.TextField(blank=True, help_text="Explanation shown after answering")
    analysis = models.TextField(blank=True, help_text="Short analysis of why this answer is correct/incorrect")
    reference_url = models.URLField(max_length=500, blank=True, null=True, help_text="Learning reference URL from documentation")
    image_url = models.URLField(max_length=1000, blank=True, null=True, help_text="Valid image URL if the question requires an image")
    version = models.IntegerField(default=1)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"Q{self.order}: {self.question_text[:50]}..."


class QuestionOption(models.Model):
    """
    Answer options for multiple choice questions
    """
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.text} ({'✓' if self.is_correct else '✗'})"


class QuizAttempt(models.Model):
    """
    User's attempt at a quiz
    """
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    score = models.FloatField(default=0, help_text="Percentage score 0-100")
    total_correct = models.IntegerField(default=0)
    total_questions = models.IntegerField(default=0)
    quiz_version = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.quiz.title} - {self.score}%"


class QuizAnswer(models.Model):
    """
    Individual answer in an attempt
    """
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(QuestionOption, on_delete=models.SET_NULL, null=True, blank=True)
    text_answer = models.TextField(blank=True, help_text="For fill-in-blank questions")
    is_correct = models.BooleanField(default=False)
    answered_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['question__order']
    
    def __str__(self):
        return f"Answer to Q{self.question.order}"
