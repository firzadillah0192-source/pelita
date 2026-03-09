"""
Core models for PELITA
"""
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class SourceFolder(models.Model):
    """
    Folders to organize learning sources into groups
    """
    FOLDER_COLORS = [
        ('#6366f1', 'Indigo'),
        ('#8b5cf6', 'Violet'),
        ('#ec4899', 'Pink'),
        ('#ef4444', 'Red'),
        ('#f97316', 'Orange'),
        ('#eab308', 'Yellow'),
        ('#22c55e', 'Green'),
        ('#14b8a6', 'Teal'),
        ('#06b6d4', 'Cyan'),
        ('#3b82f6', 'Blue'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='source_folders')
    name = models.CharField(max_length=100)
    color = models.CharField(max_length=7, choices=FOLDER_COLORS, default='#6366f1')
    icon = models.CharField(max_length=10, default='📁', help_text="Emoji icon for the folder")
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', 'name']
        unique_together = ['user', 'name']
    
    def __str__(self):
        return f"{self.icon} {self.name}"
    
    @property
    def source_count(self):
        return self.sources.count()


class ContentSource(models.Model):
    """
    External content sources (Notion pages, etc.)
    """
    SOURCE_TYPES = [
        ('notion', 'Notion'),
        ('markdown', 'Markdown File'),
        ('text', 'Plain Text'),
        ('url', 'Public URL'),
        ('pdf', 'PDF Document'),
        ('docx', 'Word Document'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    folder = models.ForeignKey(SourceFolder, on_delete=models.SET_NULL, null=True, blank=True, related_name='sources')
    name = models.CharField(max_length=255)
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES, default='notion')
    external_id = models.CharField(max_length=255, blank=True, null=True, help_text="Notion page ID or URL")
    file = models.FileField(upload_to='sources/', blank=True, null=True, help_text="Uploaded document")
    content_raw = models.TextField(blank=True, help_text="Cached raw content")
    content_parsed = models.TextField(blank=True, help_text="Parsed/cleaned content")
    last_synced = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order', '-updated_at']
    
    def __str__(self):
        return f"{self.name} ({self.get_source_type_display()})"


class StudySession(models.Model):
    """
    Track individual study sessions
    """
    SESSION_TYPES = [
        ('flashcard', 'Flashcard Review'),
        ('quiz', 'Quiz'),
        ('mixed', 'Mixed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    session_type = models.CharField(max_length=20, choices=SESSION_TYPES)
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    cards_reviewed = models.IntegerField(default=0)
    cards_correct = models.IntegerField(default=0)
    duration_minutes = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.get_session_type_display()} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def accuracy(self):
        if self.cards_reviewed == 0:
            return 0
        return round((self.cards_correct / self.cards_reviewed) * 100, 1)


class DailyProgress(models.Model):
    """
    Track daily learning progress
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.now)
    cards_studied = models.IntegerField(default=0)
    new_cards = models.IntegerField(default=0)
    review_cards = models.IntegerField(default=0)
    quizzes_taken = models.IntegerField(default=0)
    total_time_minutes = models.IntegerField(default=0)
    streak_day = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['-date']
        unique_together = ['user', 'date']
        verbose_name_plural = "Daily progress"
    
    def __str__(self):
        return f"Progress for {self.date}"


class UserProfile(models.Model):
    """
    Extended user profile for Role-Based Access Control
    """
    TIER_CHOICES = [
        ('L1', 'Student'),
        ('L2', 'Reviewer'),
        ('L3', 'Administrator'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    tier = models.CharField(max_length=5, choices=TIER_CHOICES, default='L1')
    assigned_reviewer = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='reviewees',
        help_text="The reviewer assigned to this student"
    )
    last_activity = models.DateTimeField(auto_now=True)
    auto_password = models.CharField(max_length=128, null=True, blank=True, help_text="Stores the auto-generated password for convenience")
    is_approved = models.BooleanField(default=False)
    language_preference = models.CharField(
        max_length=10, 
        choices=[('id', 'Bahasa Indonesia'), ('en', 'English')], 
        default='en',
        help_text="User's preferred UI language"
    )
    
    def __str__(self):
        return f"{self.user.username} - {self.get_tier_display()}"
    
    def save(self, *args, **kwargs):
        # Automatically sync Django User permissions for Administrators
        if self.tier == 'L3':
            self.user.is_staff = True
            self.user.is_superuser = True
            self.user.save()
        super().save(*args, **kwargs)
    
    @property
    def is_L3(self):
        return self.tier == 'L3' or self.user.is_superuser
    
    @property
    def is_L2(self):
        return self.tier == 'L2'
    
    @property
    def is_L1(self):
        return self.tier == 'L1'
        
    @property
    def can_review(self):
        return self.tier in ['L2', 'L3'] or self.user.is_superuser


# ==========================================
# SUPPORT TICKETING & CHAT BOT
# ==========================================

class ChatFlowStep(models.Model):
    title = models.CharField(max_length=100, help_text="Internal name of the step (e.g. FAQ 1)")
    bot_message = models.TextField(help_text="Message shown to user in the chat bubble")
    is_start = models.BooleanField(default=False, help_text="Is this the first message shown?")
    is_form = models.BooleanField(default=False, help_text="Does this step ask the user to fill out a support ticket?")
    form_fields = models.JSONField(default=list, blank=True, help_text="Custom form field definitions as JSON")
    
    def __str__(self):
        return self.title

class ChatFlowOption(models.Model):
    step = models.ForeignKey(ChatFlowStep, on_delete=models.CASCADE, related_name='options')
    label = models.CharField(max_length=200, help_text="Button text shown to user")
    next_step = models.ForeignKey(ChatFlowStep, on_delete=models.SET_NULL, null=True, blank=True, related_name='incoming_options')
    
    def __str__(self):
        return f"{self.step.title} -> {self.label}"

class SupportTicket(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_tickets')
    email = models.EmailField()
    phone = models.CharField(max_length=50, blank=True)
    issue = models.TextField()
    status = models.CharField(max_length=20, choices=[('open', 'Open'), ('replied', 'Replied'), ('closed', 'Closed')], default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Ticket #{self.id} - {self.user.username}"

class SupportMessage(models.Model):
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField(blank=True)
    attachment = models.ImageField(upload_to='support_attachments/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Msg #{self.id} on Ticket #{self.ticket.id}"
