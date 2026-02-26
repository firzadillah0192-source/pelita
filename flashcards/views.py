"""
Flashcard views for PELITA
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
import json

from .models import Deck, Card, CardReview
from core.models import ContentSource, StudySession, DailyProgress
from datetime import date


@login_required
def deck_delete(request, pk):
    """
    Delete a flashcard deck
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role in ['admin', 'reviewer']:
        deck = get_object_or_404(Deck, pk=pk)
    else:
        deck = get_object_or_404(Deck, pk=pk, user=request.user)
        
    title = deck.title
    deck.delete()
    
    messages.success(request, f'Deck "{title}" deleted.')
    return redirect('flashcards:list')


@login_required
def deck_edit(request, pk):
    """
    Edit deck metadata
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role in ['admin', 'reviewer']:
        deck = get_object_or_404(Deck, pk=pk)
    else:
        deck = get_object_or_404(Deck, pk=pk, user=request.user)
    
    if request.method == 'POST':
        deck.title = request.POST.get('title', deck.title)
        deck.description = request.POST.get('description', deck.description)
        deck.save()
        messages.success(request, 'Deck updated successfully.')
        return redirect('flashcards:list')

    context = {
        'deck': deck,
    }
    return render(request, 'flashcards/deck_edit.html', context)


@login_required
def deck_list(request):
    """
    List flashcard decks with role-based filtering
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role in ['admin', 'reviewer']:
        # Admins and Reviewers see all decks
        decks = Deck.objects.all().order_by('-created_at')
    else:
        # Students only see their own decks
        decks = Deck.objects.filter(user=request.user).order_by('order', '-created_at')
    
    context = {
        'decks': decks,
    }
    
    return render(request, 'flashcards/deck_list.html', context)


@login_required
def deck_create(request):
    """
    Create a new deck
    """
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        color = request.POST.get('color', '#6366f1')
        source_id = request.POST.get('source_id')
        
        source = None
        if source_id:
            source = ContentSource.objects.filter(pk=source_id).first()
        
        deck = Deck.objects.create(
            name=name,
            description=description,
            color=color,
            source=source,
        )
        
        messages.success(request, f'Deck "{name}" created!')
        return redirect('flashcards:deck_detail', pk=deck.pk)
    
    sources = ContentSource.objects.all()
    colors = ['#6366f1', '#ef4444', '#eab308', '#22c55e', '#ec4899']
    
    context = {
        'sources': sources,
        'colors': colors,
    }
    
    return render(request, 'flashcards/deck_create.html', context)


@login_required
def deck_detail(request, pk):
    """
    View deck details with role-based access control
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role in ['admin', 'reviewer']:
        deck = get_object_or_404(Deck, pk=pk)
    else:
        deck = get_object_or_404(Deck, pk=pk, user=request.user)
        
    cards = deck.cards.all()
    
    context = {
        'deck': deck,
        'cards': cards,
    }
    
    return render(request, 'flashcards/deck_detail.html', context)


@login_required
def deck_study(request, pk):
    """
    Study session for a deck
    """
    deck = get_object_or_404(Deck, pk=pk)
    
    # Get due cards
    due_cards = deck.cards.filter(next_review__lte=timezone.now()).order_by('next_review')
    
    if not due_cards.exists():
        messages.info(request, 'No cards due for review! Great job!')
        return redirect('flashcards:deck_detail', pk=pk)
    
    context = {
        'deck': deck,
        'cards': list(due_cards.values('id', 'front', 'back')),
        'total_due': due_cards.count(),
    }
    
    return render(request, 'flashcards/study.html', context)


@login_required
@require_POST
def card_review(request, pk):
    """
    Process a card review (AJAX)
    """
    card = get_object_or_404(Card, pk=pk)
    
    try:
        data = json.loads(request.body)
        quality = int(data.get('quality', 2))
        response_time = int(data.get('response_time', 0))
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({'error': 'Invalid data'}, status=400)
    
    # Process review
    new_interval = card.review(quality)
    
    # Record review
    CardReview.objects.create(
        card=card,
        quality=quality,
        response_time_ms=response_time,
    )
    
    # Update daily progress
    today = date.today()
    progress, _ = DailyProgress.objects.get_or_create(date=today)
    progress.cards_studied += 1
    if card.review_count == 1:
        progress.new_cards += 1
    else:
        progress.review_cards += 1
    progress.save()
    
    return JsonResponse({
        'success': True,
        'new_interval': new_interval,
        'next_review': card.next_review.isoformat(),
    })


@login_required
def card_add(request, deck_pk):
    """
    Add a new card to deck
    """
    deck = get_object_or_404(Deck, pk=deck_pk)
    
    if request.method == 'POST':
        front = request.POST.get('front')
        back = request.POST.get('back')
        
        Card.objects.create(
            deck=deck,
            front=front,
            back=back,
        )
        
        messages.success(request, 'Card added!')
        return redirect('flashcards:deck_detail', pk=deck_pk)
    
    context = {
        'deck': deck,
    }
    
    return render(request, 'flashcards/card_add.html', context)


@login_required
def card_edit(request, pk):
    """
    Edit a card
    """
    card = get_object_or_404(Card, pk=pk)
    
    if request.method == 'POST':
        card.front = request.POST.get('front')
        card.back = request.POST.get('back')
        card.save()
        
        messages.success(request, 'Card updated!')
        return redirect('flashcards:deck_detail', pk=card.deck.pk)
    
    context = {
        'card': card,
    }
    
    return render(request, 'flashcards/card_edit.html', context)


@login_required
def card_delete(request, pk):
    """
    Delete a card
    """
    card = get_object_or_404(Card, pk=pk)
    deck_pk = card.deck.pk
    card.delete()
    
    messages.success(request, 'Card deleted.')
    return redirect('flashcards:deck_detail', pk=deck_pk)


@login_required
def generate_cards(request, source_pk):
    """
    Generate flashcards from a content source using AI
    """
    source = get_object_or_404(ContentSource, pk=source_pk)
    
    if request.method == 'POST':
        from integrations.ai_generator import AIGenerator
        
        deck_name = request.POST.get('deck_name', source.name)
        num_cards = int(request.POST.get('num_cards', 10))
        language = request.POST.get('language', 'Indonesian')
        
        try:
            content = source.content_parsed or source.content_raw
            if not content or not content.strip():
                messages.error(request, 'Source has no content. Please Sync first.')
                return redirect('core:source_detail', pk=source_pk)
            
            generator = AIGenerator()
            cards_data = generator.generate_flashcards(
                content=content,
                num_cards=num_cards,
                language=language,
            )
            
            # Create deck and cards
            deck = Deck.objects.create(
                user=request.user,
                name=deck_name,
                source=source,
                description=f"Generated from {source.name}",
            )
            
            for card_data in cards_data:
                Card.objects.create(
                    deck=deck,
                    front=card_data['front'],
                    back=card_data['back'],
                )
            
            messages.success(request, f'Generated {len(cards_data)} flashcards!')
            return redirect('flashcards:deck_detail', pk=deck.pk)
            
        except Exception as e:
            messages.error(request, f'Error generating cards: {str(e)}')
            return redirect('core:source_detail', pk=source_pk)
    
    context = {
        'source': source,
    }
    
    return render(request, 'flashcards/generate.html', context)


@login_required
@require_POST
def deck_reorder(request):
    """
    Update the order of flashcard decks
    """
    try:
        data = json.loads(request.body)
        deck_ids = data.get('order', [])
        
        user_decks = list(Deck.objects.filter(user=request.user).values_list('id', flat=True))
        
        decks_to_update = []
        for index, deck_id in enumerate(deck_ids):
            try:
                d_id = int(deck_id)
            except ValueError:
                continue
            
            if d_id in user_decks:
                decks_to_update.append(Deck(id=d_id, order=index))
        
        if decks_to_update:
            Deck.objects.bulk_update(decks_to_update, ['order'])
            
        return JsonResponse({'success': True})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
