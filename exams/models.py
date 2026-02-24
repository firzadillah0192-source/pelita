from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from core.models import ContentSource

class Exam(models.Model):
    """
    Reviewer-assigned Exam.
    Generated from multiple sources with specific configurations.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('graded', 'Graded'),
    ]

    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_exams', help_text="Reviewer/Admin who created this exam")
    assignee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_exams', help_text="Student assigned to take this exam")
    
    # Metadata
    title = models.CharField(max_length=255, default="Exam")
    description = models.TextField(blank=True)
    
    # Configuration Snapshot (stores sources, weights, etc. used to generate this)
    config = models.JSONField(default=dict, help_text="Generation rules snapshot")
    
    # Scoring
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    score = models.FloatField(default=0, help_text="Final score (0-100)")
    passing_score = models.FloatField(default=60.0, help_text="Minimum score to pass")
    total_points = models.FloatField(default=0, help_text="Total possible points")
    time_limit_minutes = models.IntegerField(default=0, help_text="0 = no time limit")
    
    feedback = models.TextField(blank=True, help_text="Reviewer feedback")
    
    assigned_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    elapsed_seconds = models.IntegerField(default=0, help_text="Time spent in seconds")
    
    class Meta:
        ordering = ['-assigned_at']
        
    def __str__(self):
        return f"{self.title} for {self.assignee.username}"
        
    @property
    def is_passed(self):
        return self.score >= self.passing_score


class ExamQuestion(models.Model):
    """
    Specific question instance for an Exam.
    Decoupled from generic 'Question' bank to allow custom edits per exam.
    """
    TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('essay', 'Essay'),
    ]
    
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    question_type = models.CharField(max_length=50, choices=TYPE_CHOICES)
    
    # Options for MC/TF (JSON: [{'text': 'A', 'is_correct': True}, ...])
    options = models.JSONField(default=list, blank=True)
    
    # For Essay/Fill-blank
    correct_answer_text = models.TextField(blank=True, null=True)
    
    # Scoring
    points = models.FloatField(default=1.0, help_text="Points for this specific question")
    order = models.IntegerField(default=0)
    
    # Student's Answer
    student_answer_text = models.TextField(blank=True, null=True)
    student_answer_option_index = models.IntegerField(null=True, blank=True)
    student_points_awarded = models.FloatField(default=0.0)
    
    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Q {self.order} - {self.exam}"
