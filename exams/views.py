from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from .models import Exam, ExamQuestion
from .services import ExamGenerator
from core.models import UserProfile, ContentSource
import json

def is_reviewer(user):
    return user.is_authenticated and hasattr(user, 'profile') and user.profile.can_review

@login_required
def exam_list(request):
    """
    List exams based on role.
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role == 'admin' and request.user.profile.is_L3:
        exams = Exam.objects.all().order_by('-assigned_at')
        return render(request, 'exams/exam_list_reviewer.html', {'exams': exams, 'is_admin': True})
    elif active_role == 'reviewer' and request.user.profile.can_review:
        exams = Exam.objects.filter(creator=request.user).order_by('-assigned_at')
        return render(request, 'exams/exam_list_reviewer.html', {'exams': exams})
    else:
        exams = Exam.objects.filter(assignee=request.user).order_by('-assigned_at')
        return render(request, 'exams/exam_list_student.html', {'exams': exams})

@login_required
@user_passes_test(is_reviewer)
def exam_create(request):
    """
    New Wizard for creating exams
    """
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        title = request.POST.get('title', 'Exam')
        total_questions = int(request.POST.get('total_questions', 10))
        
        # Parse sources config from JSON hidden input or form fields
        # Ideally, we have dynamic form fields "source_1", "weight_1", etc.
        # For MVP, let's assume we select multiple options and split weight evenly or custom
        
        source_ids = request.POST.getlist('sources')
        weights = request.POST.getlist('weights') # If we implement custom weights input
        
        # Simple Logic: Split explicitly or evenly
        sources_config = []
        if source_ids:
            default_weight = 100 / len(source_ids)
            for idx, src_id in enumerate(source_ids):
                # Try to get custom weight if available
                w = float(weights[idx]) if idx < len(weights) and weights[idx] else default_weight
                sources_config.append({'source_id': src_id, 'weight': w})
        
        student = get_object_or_404(User, id=student_id)
        
        # Create Exam Shell
        exam = Exam.objects.create(
            creator=request.user,
            assignee=student,
            title=title,
            status='pending',
            time_limit_minutes=int(request.POST.get('time_limit_minutes', 0)),
            passing_score=float(request.POST.get('passing_score', 60)),
            config={
                'total_questions': total_questions,
                'sources': sources_config,
                'difficulty': request.POST.get('difficulty', 'medium'),
                'distribution': {
                    'multiple_choice': int(request.POST.get('pct_mc', 50)),
                    'true_false': int(request.POST.get('pct_tf', 30)),
                    'essay': int(request.POST.get('pct_essay', 20))
                }
            }
        )
        
        # Generate Content
        generator = ExamGenerator(exam)
        generator.generate(sources_config)
        
        messages.success(request, f"Exam '{title}' generated for {student.username} with {exam.questions.count()} questions.")
        return redirect('exams:list')
        
    students = UserProfile.objects.filter(assigned_reviewer=request.user).select_related('user')
    selected_student_id = request.GET.get('student_id')
    
    if selected_student_id:
        sources = ContentSource.objects.filter(user_id=selected_student_id)
    else:
        sources = ContentSource.objects.none()
    
    # helper to ensure safe int conversion
    try:
        selected_student_id = int(selected_student_id) if selected_student_id else None
    except (ValueError, TypeError):
        selected_student_id = None
    
    return render(request, 'exams/exam_create_wizard.html', {
        'students': students,
        'sources': sources,
        'selected_student_id': selected_student_id
    })

@login_required
@user_passes_test(is_reviewer)
def exam_edit(request, pk):
    """
    Edit an existing exam (only if pending)
    """
    exam = get_object_or_404(Exam, pk=pk)
    
    # Permission check: Only creator can edit
    if exam.creator != request.user:
        messages.error(request, "Permission denied.")
        return redirect('exams:list')
        
    # Status check: Only pending exams can be edited
    if exam.status != 'pending':
        messages.error(request, "Cannot edit an exam that is already in progress or completed.")
        return redirect('exams:list')
        
    if request.method == 'POST':
        title = request.POST.get('title')
        total_questions = int(request.POST.get('total_questions', 10))
        time_limit = request.POST.get('time_limit_minutes', 0)
        
        # Parse sources config
        source_ids = request.POST.getlist('sources')
        weights = request.POST.getlist('weights')
        
        sources_config = []
        if source_ids:
            default_weight = 100 / len(source_ids)
            for idx, src_id in enumerate(source_ids):
                # Try to get custom weight if available
                w = float(weights[idx]) if idx < len(weights) and weights[idx] else default_weight
                sources_config.append({'source_id': src_id, 'weight': w})
                
        # Update Exam Shell
        if title:
            exam.title = title
            
        try:
            exam.time_limit_minutes = int(time_limit)
        except (ValueError, TypeError):
            pass

        try:
            exam.passing_score = float(request.POST.get('passing_score', 60))
        except (ValueError, TypeError):
            pass

        # Update Config
        exam.config = {
            'total_questions': total_questions,
            'sources': sources_config,
            'difficulty': request.POST.get('difficulty', 'medium'),
            'distribution': {
                'multiple_choice': int(request.POST.get('pct_mc', 50)),
                'true_false': int(request.POST.get('pct_tf', 30)),
                'essay': int(request.POST.get('pct_essay', 20))
            }
        }
        exam.save()
        
        # Danger Zone: Delete existing questions
        exam.questions.all().delete()
        
        # Regenerate Content
        generator = ExamGenerator(exam)
        generator.generate(sources_config)
        
        messages.success(request, f"Exam '{exam.title}' re-generated with {exam.questions.count()} new questions.")
        return redirect('exams:list')
        
    # Prepare context for the form (Edit Mode)
    # We need to pass the student's sources to the template
    sources = ContentSource.objects.filter(user=exam.assignee)
    
    # Helper to check if source is selected in current config
    current_source_ids = [str(s.get('source_id')) for s in exam.config.get('sources', [])]
    # Helper for weights map {id: weight}
    current_weights = {str(s.get('source_id')): s.get('weight') for s in exam.config.get('sources', [])}
    
    return render(request, 'exams/exam_edit.html', {
        'exam': exam,
        'sources': sources,
        'current_source_ids': current_source_ids,
        'current_weights': current_weights
    })

from django.http import JsonResponse, HttpResponseBadRequest

# ... existing imports ...

@login_required
def exam_take(request, pk):
    exam = get_object_or_404(Exam, pk=pk, assignee=request.user)
    
    if exam.status in ('completed', 'graded'):
        return redirect('exams:detail', pk=pk)
        
    if request.method == 'POST':
        if exam.status == 'pending':
            exam.status = 'in_progress'
            exam.started_at = timezone.now()
            exam.elapsed_seconds = 0
            exam.save()
        return redirect('exams:take', pk=pk)
    
    if exam.status != 'in_progress':
        return render(request, 'exams/exam_start.html', {'exam': exam})
    
    # Calculate remaining time (using elapsed_seconds for pause support)
    remaining_seconds = -1
    if exam.time_limit_minutes > 0:
        limit_seconds = exam.time_limit_minutes * 60
        remaining_seconds = max(0, int(limit_seconds - exam.elapsed_seconds))
        
        # Auto-fail if time expired
        if remaining_seconds == 0:
            exam.status = 'graded'
            exam.score = 0
            exam.completed_at = timezone.now()
            exam.save()
            messages.warning(request, "Time expired! Exam auto-submitted.")
            return redirect('exams:detail', pk=pk)

    return render(request, 'exams/exam_take.html', {
        'exam': exam,
        'remaining_seconds': remaining_seconds,
        'elapsed_seconds': exam.elapsed_seconds,
    })

@login_required
def exam_heartbeat(request, pk):
    import json
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=400)
        
    exam = get_object_or_404(Exam, pk=pk, assignee=request.user)
    if exam.status != 'in_progress':
        return JsonResponse({'status': 'invalid_status'})
        
    try:
        data = json.loads(request.body)
        increment = int(data.get('increment', 10))
    except:
        increment = 10
        
    exam.elapsed_seconds += increment
    exam.save()
    
    remaining = -1
    if exam.time_limit_minutes > 0:
        remaining = max(0, (exam.time_limit_minutes * 60) - exam.elapsed_seconds)
        
    return JsonResponse({'status': 'ok', 'remaining': remaining})

@login_required
def exam_submit(request, pk):
    exam = get_object_or_404(Exam, pk=pk, assignee=request.user)
    
    if request.method == 'POST':
        score = 0
        total_possible = 0
        
        # Process each question
        for question in exam.questions.all():
            total_possible += question.points
            
            # Get user answer
            user_input = request.POST.get(f'q_{question.id}')
            
            if question.question_type in ['multiple_choice', 'true_false']:
                selected_opt = None
                for opt in question.options:
                    if opt['text'] == user_input:
                        selected_opt = opt
                        break
                
                if selected_opt and selected_opt.get('is_correct'):
                    question.student_points_awarded = question.points
                    score += question.points
                
                question.student_answer_text = user_input
                question.save()
                
            elif question.question_type == 'essay':
                question.student_answer_text = user_input
                question.student_points_awarded = 0 
                question.save()
                
        final_score = (score / total_possible) * 100 if total_possible > 0 else 0
        
        exam.status = 'completed'
        has_essay = exam.questions.filter(question_type='essay').exists()
        if not has_essay:
            exam.status = 'graded'
            
        exam.score = final_score
        exam.completed_at = timezone.now()
        exam.save()
        
        messages.success(request, f"Exam submitted! Score: {final_score:.1f}%")
        return redirect('exams:detail', pk=pk)
        
    return redirect('exams:take', pk=pk)

@login_required
def exam_detail(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    
    # Check permission
    if request.user != exam.assignee and request.user != exam.creator and not request.user.is_staff:
        messages.error(request, "Permission denied.")
        return redirect('core:dashboard')
        
    return render(request, 'exams/exam_detail.html', {'exam': exam})

@login_required
@user_passes_test(is_reviewer)
def exam_delete(request, pk):
    """Delete an exam (only by creator)"""
    exam = get_object_or_404(Exam, pk=pk)
    
    if exam.creator != request.user and not request.user.is_staff:
        messages.error(request, "Permission denied.")
        return redirect('exams:list')
    
    if request.method == 'POST':
        title = exam.title
        exam.questions.all().delete()
        exam.delete()
        messages.success(request, f"Exam '{title}' has been deleted.")
        return redirect('exams:list')
    
    return redirect('exams:list')

@login_required
def exam_retake(request, pk):
    """Reset exam so student can retake it"""
    exam = get_object_or_404(Exam, pk=pk, assignee=request.user)
    
    if request.method == 'POST':
        # Reset exam state
        exam.status = 'pending'
        exam.score = 0
        exam.started_at = None
        exam.completed_at = None
        exam.elapsed_seconds = 0
        exam.save()
        
        # Clear all student answers
        # Clear all student answers and shuffle questions
        import random
        questions = list(exam.questions.all())
        random.shuffle(questions)
        
        for idx, question in enumerate(questions):
            question.student_answer_text = ''
            question.student_answer_option_index = None
            question.student_points_awarded = 0
            question.order = idx + 1
            question.save()
        
        messages.success(request, "Exam reset! You can start again.")
        return redirect('exams:take', pk=pk)
    
    return redirect('exams:detail', pk=pk)
