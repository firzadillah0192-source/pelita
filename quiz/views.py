"""
Quiz views for PELITA
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
import json

from .models import Quiz, Question, QuestionOption, QuizAttempt, QuizAnswer
from core.models import ContentSource, DailyProgress, SourceFolder
from django.db.models import Count
from django.contrib.auth.models import User
from datetime import date


@login_required
def quiz_list(request):
    """
    List quizzes with role-based filtering and folder grouping
    """
    active_role = request.session.get('active_role', 'student')
    user_id = request.GET.get('user_id')
    folder_id = request.GET.get('folder')
    
    is_staff_role = active_role in ['admin', 'reviewer']
    
    selected_user = None
    selected_folder = None
    folders = None
    unfiled_quizzes = None
    
    if user_id and is_staff_role:
        selected_user = get_object_or_404(User, id=user_id)
        target_user = selected_user
    elif is_staff_role and not folder_id:
        # Staff view: group by user initially
        user_grouped_quizzes = User.objects.annotate(
            quiz_count=Count('quiz')
        ).filter(quiz_count__gt=0).order_by('-quiz_count')
        context = {
            'quizzes': None,
            'user_grouped_quizzes': user_grouped_quizzes,
            'selected_user': None,
            'folders': None,
            'selected_folder': None,
            'unfiled_quizzes': None,
            'recent_attempts': [],
        }
        return render(request, 'quiz/quiz_list.html', context)
    else:
        target_user = request.user
        
    # Get attempts for deduplication
    all_att = QuizAttempt.objects.filter(user=target_user).select_related('quiz').order_by('-completed_at')
    limit = 5 if not is_staff_role else 10
    recent_attempts = []
    seen_quizzes = set()
    for att in all_att:
        if att.quiz_id not in seen_quizzes:
            recent_attempts.append(att)
            seen_quizzes.add(att.quiz_id)
        if len(recent_attempts) >= limit:
            break

    # Folder view: show quizzes inside a specific folder
    if folder_id:
        if folder_id == 'unfiled':
            quizzes = Quiz.objects.filter(user=target_user, folder__isnull=True).order_by('order', '-created_at')
            selected_folder = 'unfiled'
        else:
            selected_folder = get_object_or_404(SourceFolder, pk=folder_id, user=target_user)
            quizzes = Quiz.objects.filter(user=target_user, folder=selected_folder).order_by('order', '-created_at')
        
        context = {
            'quizzes': quizzes,
            'user_grouped_quizzes': None,
            'selected_user': selected_user,
            'folders': None,
            'selected_folder': selected_folder,
            'unfiled_quizzes': None,
            'recent_attempts': recent_attempts,
        }
        return render(request, 'quiz/quiz_list.html', context)
    
    # Default view: show folders + unfiled quizzes
    folders = SourceFolder.objects.filter(user=target_user).order_by('order', 'name')
    unfiled_quizzes = Quiz.objects.filter(user=target_user, folder__isnull=True).order_by('order', '-created_at')
    
    context = {
        'quizzes': None,
        'user_grouped_quizzes': None,
        'selected_user': selected_user,
        'folders': folders,
        'selected_folder': None,
        'unfiled_quizzes': unfiled_quizzes,
        'recent_attempts': recent_attempts,
    }
    
    return render(request, 'quiz/quiz_list.html', context)


@login_required
def quiz_detail(request, pk):
    """
    View quiz details with role-based access control
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role in ['admin', 'reviewer']:
        quiz = get_object_or_404(Quiz, pk=pk)
    else:
        quiz = get_object_or_404(Quiz, pk=pk, user=request.user)
        
    attempts = quiz.attempts.all().order_by('-completed_at')
    
    context = {
        'quiz': quiz,
        'attempts': attempts,
    }
    
    return render(request, 'quiz/quiz_detail.html', context)


@login_required
def quiz_start(request, pk):
    """
    Start a quiz attempt
    """
    quiz = get_object_or_404(Quiz, pk=pk)
    
    # Create new attempt
    attempt = QuizAttempt.objects.create(
        user=request.user,
        quiz=quiz,
        total_questions=quiz.total_questions,
        quiz_version=quiz.version,
    )
    
    return redirect('quiz:take', attempt_pk=attempt.pk)


@login_required
def quiz_take(request, attempt_pk):
    """
    Take the quiz (answer questions)
    """
    attempt = get_object_or_404(QuizAttempt, pk=attempt_pk)
    
    if attempt.completed_at:
        return redirect('quiz:result', attempt_pk=attempt_pk)
    
    questions = attempt.quiz.questions.filter(version=attempt.quiz_version).prefetch_related('options').all()
    answered_ids = set(attempt.answers.values_list('question_id', flat=True))
    
    context = {
        'attempt': attempt,
        'quiz': attempt.quiz,
        'questions': questions,
        'answered_ids': answered_ids,
    }
    
    return render(request, 'quiz/quiz_take.html', context)


@login_required
@require_POST
def quiz_submit(request, attempt_pk):
    """
    Submit quiz answers
    """
    attempt = get_object_or_404(QuizAttempt, pk=attempt_pk)
    
    if attempt.completed_at:
        return JsonResponse({
            'error': 'Quiz already completed', 
            'redirect_url': f'/quiz/result/{attempt.pk}/'
        }, status=400)
    
    try:
        data = json.loads(request.body)
        answers = data.get('answers', {})
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid data'}, status=400)
    
    correct_count = 0
    
    for question_id, answer_data in answers.items():
        question = Question.objects.filter(pk=question_id).first()
        if not question:
            continue
        
        # Determine if correct
        is_correct = False
        selected_option = None
        text_answer = ''
        
        if question.question_type == 'multiple_choice':
            option_id = answer_data.get('option_id')
            selected_option = QuestionOption.objects.filter(pk=option_id).first() if option_id else None
            if selected_option and selected_option.is_correct:
                is_correct = True
        
        elif question.question_type == 'true_false':
            option_id = answer_data.get('option_id')
            selected_option = QuestionOption.objects.filter(pk=option_id).first() if option_id else None
            if selected_option and selected_option.is_correct:
                is_correct = True
        
        elif question.question_type == 'fill_blank':
            text_answer = answer_data.get('text', '').strip().lower()
            correct_option = question.options.filter(is_correct=True).first()
            if correct_option and text_answer and text_answer == correct_option.text.strip().lower():
                is_correct = True
        
        if is_correct:
            correct_count += 1
        
        # Record answer
        QuizAnswer.objects.create(
            attempt=attempt,
            question=question,
            selected_option=selected_option,
            text_answer=text_answer,
            is_correct=is_correct,
        )
    
    # Finalize attempt
    attempt.completed_at = timezone.now()
    attempt.total_correct = correct_count
    attempt.score = round((correct_count / attempt.total_questions) * 100, 1) if attempt.total_questions > 0 else 0
    attempt.save()
    
    # Update daily progress
    today = date.today()
    progress, _ = DailyProgress.objects.get_or_create(user=request.user, date=today)
    progress.quizzes_taken += 1
    progress.save()
    
    return JsonResponse({
        'success': True,
        'score': attempt.score,
        'correct': correct_count,
        'total': attempt.total_questions,
        'redirect_url': f'/quiz/result/{attempt.pk}/',
    })


@login_required
def quiz_result(request, attempt_pk):
    """
    View quiz results
    """
    attempt = get_object_or_404(QuizAttempt, pk=attempt_pk)
    answers = attempt.answers.select_related('question', 'selected_option').all()
    
    context = {
        'attempt': attempt,
        'quiz': attempt.quiz,
        'answers': answers,
    }
    
    return render(request, 'quiz/quiz_result.html', context)


@login_required
def generate_quiz(request, source_pk=None):
    """
    Generate quiz from content source using AI
    """
    if request.method == 'POST':
        source_id = request.POST.get('source_id')
        if not source_pk and source_id:
            source_pk = source_id
            
        if not source_pk:
            messages.error(request, 'Please select a source.')
            return redirect('quiz:generate')
            
        source = get_object_or_404(ContentSource, pk=source_pk)
        from integrations.ai_generator import AIGenerator
        
        quiz_title = request.POST.get('title', f"Quiz: {source.name}")
        if not quiz_title.strip():
            quiz_title = f"Quiz: {source.name}"
            
        difficulty = request.POST.get('difficulty', 'medium')
        num_questions = int(request.POST.get('num_questions', 10))
        question_types = request.POST.getlist('question_types', ['multiple_choice'])
        language = request.POST.get('language', 'Indonesian')
        
        try:
            content = source.content_parsed or source.content_raw
            if not content or not content.strip():
                messages.error(request, 'Source has no content. Please Sync first.')
                return redirect('core:source_detail', pk=source_pk)

            generator = AIGenerator()
            questions_data = generator.generate_quiz(
                content=content,
                num_questions=num_questions,
                difficulty=difficulty,
                question_types=question_types,
                language=language,
            )
            
            # Create quiz
            quiz = Quiz.objects.create(
                user=request.user,
                title=quiz_title,
                source=source,
                folder=source.folder, # Inherit folder from source
                difficulty=difficulty,
                description=f"Generated from {source.name}",
            )
            
            for i, q_data in enumerate(questions_data):
                question = Question.objects.create(
                    quiz=quiz,
                    question_type=q_data.get('type', 'multiple_choice'),
                    question_text=q_data['question'],
                    explanation=q_data.get('explanation', ''),
                    analysis=q_data.get('analysis', ''),
                    reference_url=q_data.get('reference_url', ''),
                    image_url=q_data.get('image_url', ''),
                    order=i + 1,
                )
                
                for j, opt in enumerate(q_data.get('options', [])):
                    QuestionOption.objects.create(
                        question=question,
                        text=opt['text'],
                        is_correct=opt.get('is_correct', False),
                        order=j + 1,
                    )
            
            messages.success(request, f'Generated quiz with {len(questions_data)} questions!')
            return redirect('quiz:detail', pk=quiz.pk)
            
        except Exception as e:
            error_msg = str(e)
            if '429' in error_msg or 'RESOURCE_EXHAUSTED' in error_msg:
                messages.error(request, 'Server AI sedang sibuk (kapasitas penuh). Silakan coba lagi dalam beberapa menit.')
            else:
                messages.error(request, f'Error generating quiz: {error_msg}')
            return redirect('core:source_detail', pk=source_pk)
    
    source = None
    if source_pk:
        source = get_object_or_404(ContentSource, pk=source_pk)
    
    # We only show sources belonging to the user for the dropdown
    sources = ContentSource.objects.filter(user=request.user)
    
    context = {
        'source': source,
        'sources': sources,
    }
    
    return render(request, 'quiz/generate.html', context)


@login_required
def quiz_delete(request, pk):
    """
    Delete a quiz
    """
    quiz = get_object_or_404(Quiz, pk=pk)
    title = quiz.title
    quiz.delete()
    
    messages.success(request, f'Quiz "{title}" deleted.')
    return redirect('quiz:list')


@login_required
def attempt_delete(request, pk):
    """
    Delete a quiz attempt (history)
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role in ['admin', 'reviewer']:
        attempt = get_object_or_404(QuizAttempt, pk=pk)
    else:
        attempt = get_object_or_404(QuizAttempt, pk=pk, user=request.user)
        
    quiz_id = attempt.quiz.id
    quiz_title = attempt.quiz.title
    attempt.delete()
    
    messages.success(request, f'History for "{quiz_title}" deleted.')
    return redirect('quiz:detail', pk=quiz_id)


@login_required
def quiz_edit(request, pk):
    """
    Edit quiz metadata OR Regenerate questions
    """
    active_role = request.session.get('active_role', 'student')
    
    # Only allow owner or admin/reviewer to edit
    if active_role in ['admin', 'reviewer']:
        quiz = get_object_or_404(Quiz, pk=pk)
    else:
        quiz = get_object_or_404(Quiz, pk=pk, user=request.user)
    
    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        
        if action == 'save':
            # Metadata update
            quiz.title = request.POST.get('title', quiz.title)
            quiz.description = request.POST.get('description', quiz.description)
            folder_id = request.POST.get('folder', '')
            
            if folder_id == '':
                quiz.folder = None
            else:
                folder = SourceFolder.objects.filter(pk=folder_id, user=request.user).first()
                quiz.folder = folder
                
            quiz.save()
            messages.success(request, 'Quiz updated successfully.')
            return redirect('quiz:list')
            
        elif action == 'regenerate':
            # Regenerate Logic
            from integrations.ai_generator import AIGenerator
            
            # Get new params
            new_difficulty = request.POST.get('difficulty', quiz.difficulty)
            try:
                new_num = int(request.POST.get('num_questions', quiz.questions.count()))
            except ValueError:
                new_num = 10
                
            question_types = request.POST.getlist('question_types', ['multiple_choice'])
            language = request.POST.get('language', 'Indonesian')
            
            # Validation
            source = quiz.source
            if not source:
                messages.error(request, 'Cannot regenerate: Source missing.')
                return redirect('quiz:edit', pk=pk)
                
            content = source.content_parsed or source.content_raw
            if not content:
                messages.error(request, 'Source content is empty.')
                return redirect('quiz:edit', pk=pk)
                
            try:
                generator = AIGenerator()
                questions_data = generator.generate_quiz(
                    content=content,
                    num_questions=new_num,
                    difficulty=new_difficulty,
                    question_types=question_types,
                    language=language,
                )
                
                # Update Quiz Metadata
                from django.db.models import Max
                max_v = quiz.questions.aggregate(Max('version'))['version__max'] or 0
                quiz.difficulty = new_difficulty
                quiz.version = max_v + 1
                quiz.save()
                
                # Insert NEW QUESTIONS
                for i, q_data in enumerate(questions_data):
                    question = Question.objects.create(
                        quiz=quiz,
                        question_type=q_data.get('type', 'multiple_choice'),
                        question_text=q_data['question'],
                        explanation=q_data.get('explanation', ''),
                        analysis=q_data.get('analysis', ''),
                        reference_url=q_data.get('reference_url', ''),
                        image_url=q_data.get('image_url', ''),
                        version=quiz.version,
                        order=i + 1,
                    )
                    
                    for j, opt in enumerate(q_data.get('options', [])):
                        QuestionOption.objects.create(
                            question=question,
                            text=opt['text'],
                            is_correct=opt.get('is_correct', False),
                            order=j + 1,
                        )
                
                messages.success(request, f'Quiz regenerated with {len(questions_data)} new questions!')
                return redirect('quiz:detail', pk=pk)
                
            except Exception as e:
                error_msg = str(e)
                if '429' in error_msg or 'RESOURCE_EXHAUSTED' in error_msg:
                    messages.error(request, 'Server AI sedang sibuk (kapasitas penuh). Silakan coba lagi dalam beberapa menit.')
                else:
                    messages.error(request, f"Regeneration failed: {error_msg}")
                return redirect('quiz:edit', pk=pk)
                
        elif action == 'restore_version':
            try:
                version_to_restore = int(request.POST.get('version', 1))
                if quiz.questions.filter(version=version_to_restore).exists():
                    quiz.version = version_to_restore
                    quiz.save()
                    messages.success(request, f'Quiz actively restored to Version {version_to_restore}.')
                else:
                    messages.error(request, f'Version {version_to_restore} not found.')
            except ValueError:
                messages.error(request, 'Invalid version number.')
            return redirect('quiz:edit', pk=pk)

    # Get distinct versions that have questions
    versions = list(quiz.questions.values_list('version', flat=True).distinct().order_by('-version'))
    folders = SourceFolder.objects.filter(user=request.user).order_by('order', 'name')

    context = {
        'quiz': quiz,
        'source': quiz.source,
        'versions': versions,
        'is_easy': quiz.difficulty == 'easy',
        'is_medium': quiz.difficulty == 'medium',
        'is_hard': quiz.difficulty == 'hard',
        'folders': folders,
    }
    return render(request, 'quiz/quiz_edit.html', context)

@login_required
@require_POST
def quiz_move_folder(request):
    """
    Move a quiz to a different folder (AJAX)
    """
    try:
        data = json.loads(request.body)
        quiz_id = data.get('quiz_id')
        folder_id = data.get('folder_id')
        
        quiz = get_object_or_404(Quiz, pk=quiz_id, user=request.user)
        
        if folder_id:
            folder = get_object_or_404(SourceFolder, pk=folder_id, user=request.user)
            quiz.folder = folder
        else:
            quiz.folder = None
            
        quiz.save()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_POST
def quiz_reorder(request):
    """
    Update the order of quizzes based on drag-and-drop
    """
    try:
        data = json.loads(request.body)
        quiz_ids = data.get('order', [])
        
        # Security check: ensure user owns these quizzes (unless admin)
        # For simplicity, we just filter by user if not admin
        active_role = request.session.get('active_role', 'student')
        
        if active_role in ['admin', 'reviewer']:
            current_quizzes = list(Quiz.objects.filter(pk__in=quiz_ids).values_list('id', flat=True))
        else:
            current_quizzes = list(Quiz.objects.filter(user=request.user, pk__in=quiz_ids).values_list('id', flat=True))
        
        quizzes_to_update = []
        for index, quiz_id in enumerate(quiz_ids):
            try:
                q_id = int(quiz_id)
            except ValueError:
                continue
                
            if q_id in current_quizzes:
                quizzes_to_update.append(Quiz(id=q_id, order=index))
        
        if quizzes_to_update:
            Quiz.objects.bulk_update(quizzes_to_update, ['order'])
            
        return JsonResponse({'success': True})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
