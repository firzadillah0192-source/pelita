"""
Flashcard models with Spaced Repetition System (SRS)
"""
from django.db import models
from django.utils import timezone
from datetime import timedelta
from core.models import ContentSource
from django.contrib.auth.models import User


class Deck(models.Model):
    """
    Collection of flashcards
    """
    name = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    folder = models.ForeignKey('core.SourceFolder', on_delete=models.SET_NULL, null=True, blank=True, related_name='decks')
    description = models.TextField(blank=True)
    source = models.ForeignKey(ContentSource, on_delete=models.SET_NULL, null=True, blank=True)
    color = models.CharField(max_length=7, default='#6366f1', help_text="Hex color for deck")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order', '-updated_at']
    
    def __str__(self):
        return self.name
    
    @property
    def total_cards(self):
        return self.cards.count()
    
    @property
    def due_cards(self):
        return self.cards.filter(next_review__lte=timezone.now()).count()
    
    @property
    def new_cards(self):
        return self.cards.filter(review_count=0).count()


class Card(models.Model):
    """
    Individual flashcard with SRS data
    """
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name='cards')
    front = models.TextField(help_text="Question or prompt")
    back = models.TextField(help_text="Answer or explanation")
    
    # SRS Fields (SM-2 based)
    ease_factor = models.FloatField(default=2.5, help_text="Difficulty factor (1.3 - 5.0)")
    interval = models.IntegerField(default=0, help_text="Current interval in days")
    repetitions = models.IntegerField(default=0, help_text="Successful reviews in a row")
    next_review = models.DateTimeField(default=timezone.now)
    review_count = models.IntegerField(default=0, help_text="Total times reviewed")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['next_review']
    
    def __str__(self):
        return f"{self.front[:50]}..."
    
    def review(self, quality: int):
        """
        Process a review with the given quality rating.
        Quality: 0=Again, 1=Hard, 2=Good, 3=Easy
        Maps to SM-2 scale: 0-5
        
        Returns the new interval in days.
        """
        # Map our 0-3 scale to SM-2 0-5 scale
        sm2_quality = {0: 0, 1: 2, 2: 4, 3: 5}[min(quality, 3)]
        
        # Update ease factor
        self.ease_factor = max(1.3, self.ease_factor + (0.1 - (5 - sm2_quality) * (0.08 + (5 - sm2_quality) * 0.02)))
        
        if sm2_quality < 3:
            # Failed - reset
            self.repetitions = 0
            self.interval = 1
        else:
            # Success
            if self.repetitions == 0:
                self.interval = 1
            elif self.repetitions == 1:
                self.interval = 6
            else:
                self.interval = round(self.interval * self.ease_factor)
            
            self.repetitions += 1
        
        # Set next review date
        self.next_review = timezone.now() + timedelta(days=self.interval)
        self.review_count += 1
        self.save()
        
        return self.interval


class CardReview(models.Model):
    """
    History of card reviews
    """
    QUALITY_CHOICES = [
        (0, 'Again'),
        (1, 'Hard'),
        (2, 'Good'),
        (3, 'Easy'),
    ]
    
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name='reviews')
    quality = models.IntegerField(choices=QUALITY_CHOICES)
    response_time_ms = models.IntegerField(default=0, help_text="Time taken to respond in ms")
    reviewed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-reviewed_at']
    
    def __str__(self):
        return f"{self.card} - {self.get_quality_display()}"
