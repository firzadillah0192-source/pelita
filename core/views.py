"""
Core views for PELITA dashboard and sources
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.mail import send_mail
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.views.decorators.http import require_POST
import json
from django.db.models import Sum, Count, Avg
from datetime import date, timedelta

from .models import SourceFolder, ContentSource, StudySession, DailyProgress, UserProfile
from django.contrib.auth import login
from flashcards.models import Deck, Card
from quiz.models import Quiz, QuizAttempt
from exams.models import Exam


@login_required
def switch_role(request):
    """
    Toggle or set the active role for special users
    """
    if not hasattr(request.user, 'profile'):
        UserProfile.objects.create(user=request.user)
        
    if not request.user.profile.can_review:
        messages.error(request, "Permission denied.")
        return redirect('core:dashboard')
        
    requested_role = request.GET.get('role')
    current_role = request.session.get('active_role', 'student')
    
    if requested_role in ['student', 'reviewer', 'admin']:
        # Validate permissions
        if requested_role == 'admin' and not request.user.profile.is_L3:
            requested_role = 'reviewer'
        if requested_role == 'reviewer' and not request.user.profile.can_review:
            requested_role = 'student'
            
        request.session['active_role'] = requested_role
        
        # Professional naming for messages
        role_label = "Administrator" if requested_role == 'admin' else requested_role.title()
        messages.success(request, f"Welcome to {role_label} mode.")
    else:
        # 3-way toggle logic for Admins
        if request.user.profile.is_L3:
            if current_role == 'student': new_role = 'reviewer'
            elif current_role == 'reviewer': new_role = 'admin'
            else: new_role = 'student'
        else:
            new_role = 'reviewer' if current_role == 'student' else 'student'
            
        request.session['active_role'] = new_role
        role_label = "Administrator" if new_role == 'admin' else new_role.title()
        messages.success(request, f"Switched to {role_label} view.")
        
    return redirect('core:dashboard')


@login_required
def select_role(request):
    """
    Display role selection cards for L2/L3 users
    """
    if not request.user.profile.can_review:
        return redirect('core:dashboard')
    
    return render(request, 'core/select_role.html')


@login_required
def dashboard(request):
    """
    Main dashboard with stats and overview
    Smart dashboard based on active_role
    """
    # Ensure profile exists
    if not hasattr(request.user, 'profile'):
        UserProfile.objects.create(user=request.user)
    
    # Check for approval
    if not request.user.profile.is_approved:
        return render(request, 'core/pending_approval.html')
    
    # Determine active role
    # Default to 'student' unless switched
    active_role = request.session.get('active_role', 'student')
    
    # Force student role if not capable of reviewing
    if not request.user.profile.can_review:
        active_role = 'student'
        request.session['active_role'] = 'student'
    
    # NEW: Redirect to role selection if multi-role and no role picked yet
    if request.user.profile.can_review and not request.session.get('active_role'):
        return redirect('core:select_role')

    context = {
        'active_role': active_role,
        'user_tier': request.user.profile.tier,
        'can_review': request.user.profile.can_review,
    }

    if active_role == 'reviewer':
        # --- REVIEWER DASHBOARD ---
        # 1. Assigned Students
        my_students = User.objects.filter(profile__assigned_reviewer=request.user)
        
        # 2. Exams to Grade (status='completed')
        exams_to_grade = Exam.objects.filter(creator=request.user, status='completed')
        
        # 3. Recent Activity (Quizzes taken by students)
        recent_student_activity = QuizAttempt.objects.filter(user__in=my_students).order_by('-completed_at')[:5]
        
        context.update({
            'my_students': my_students,
            'exams_to_grade': exams_to_grade,
            'recent_student_activity': recent_student_activity,
            'total_students': my_students.count(),
            'pending_grades': exams_to_grade.count(),
        })
        
        return render(request, 'core/dashboard_reviewer.html', context)

    elif request.user.profile.is_L3 and active_role == 'admin':
        # --- ADMIN DASHBOARD ---
        total_users = User.objects.count()
        recent_users = User.objects.order_by('-date_joined')[:5]
        total_sources = ContentSource.objects.count()
        
        context.update({
            'active_role': 'admin',
            'total_users': total_users,
            'recent_users': recent_users,
            'total_sources': total_sources,
        })
        return render(request, 'core/dashboard_admin.html', context)

    else:
        # --- LEARNER DASHBOARD ---
        today = date.today()
        
        # Get or create today's progress
        daily_progress, _ = DailyProgress.objects.get_or_create(user=request.user, date=today)
        
        from django.db.models import Q
        
        # Calculate streak (Cards Studied OR Quizzes Taken)
        streak = 0
        
        # Check if user studied today
        has_studied_today = DailyProgress.objects.filter(
            Q(cards_studied__gt=0) | Q(quizzes_taken__gt=0),
            user=request.user, 
            date=today
        ).exists()
        
        if has_studied_today:
            streak = 1
            check_date = today - timedelta(days=1)
        else:
            streak = 0
            check_date = today - timedelta(days=1)
            # If they haven't studied today, their streak might still be alive from yesterday
            
        # Count backwards for consecutive previous days
        while DailyProgress.objects.filter(Q(cards_studied__gt=0) | Q(quizzes_taken__gt=0), user=request.user, date=check_date).exists():
            if streak == 0:
                streak = 1 # Start counting past streak
            else:
                streak += 1
            check_date -= timedelta(days=1)
        
        # Stats
        total_cards = Card.objects.filter(deck__user=request.user).count()
        due_cards = Card.objects.filter(deck__user=request.user, next_review__lte=timezone.now()).count()
        total_decks = Deck.objects.filter(user=request.user).count()
        total_quizzes = Quiz.objects.filter(user=request.user).count()
        
        # Pending Exams (Assigned to me)
        pending_exams = Exam.objects.filter(assignee=request.user, status__in=['pending', 'in_progress'])
        
        # Recent sessions
        recent_sessions = StudySession.objects.filter(user=request.user).all()[:5]
        
        # Recent sources
        recent_sources = ContentSource.objects.filter(user=request.user).all()[:5]
        
        context.update({
            'daily_progress': daily_progress,
            'streak': streak,
            'total_cards': total_cards,
            'due_cards': due_cards,
            'total_decks': total_decks,
            'total_quizzes': total_quizzes,
            'pending_exams': pending_exams,
            'recent_sessions': recent_sessions,
            'recent_sources': recent_sources,
        })
        
        return render(request, 'core/dashboard.html', context)


@login_required
def source_list(request):
    """
    List content sources with role-based filtering, folder grouping, and drill-down
    """
    active_role = request.session.get('active_role', 'student')
    user_id = request.GET.get('user_id')
    folder_id = request.GET.get('folder')
    
    is_staff_role = active_role in ['admin', 'reviewer']
    
    selected_user = None
    selected_folder = None
    folders = None
    unfiled_sources = None
    
    if user_id and is_staff_role:
        selected_user = get_object_or_404(User, id=user_id)
        target_user = selected_user
    elif is_staff_role and not folder_id:
        # Staff view: group by user initially
        user_grouped_sources = User.objects.annotate(
            source_count=Count('contentsource')
        ).filter(source_count__gt=0).order_by('-source_count')
        context = {
            'sources': None,
            'user_grouped_sources': user_grouped_sources,
            'selected_user': None,
            'folders': None,
            'selected_folder': None,
            'unfiled_sources': None,
        }
        return render(request, 'core/sources_list.html', context)
    else:
        target_user = request.user
    
    # Folder view: show sources inside a specific folder
    if folder_id:
        if folder_id == 'unfiled':
            sources = ContentSource.objects.filter(user=target_user, folder__isnull=True).order_by('order', '-created_at')
            selected_folder = 'unfiled'
        else:
            selected_folder = get_object_or_404(SourceFolder, pk=folder_id, user=target_user)
            sources = ContentSource.objects.filter(user=target_user, folder=selected_folder).order_by('order', '-created_at')
        
        context = {
            'sources': sources,
            'user_grouped_sources': None,
            'selected_user': selected_user,
            'folders': None,
            'selected_folder': selected_folder,
            'unfiled_sources': None,
        }
        return render(request, 'core/sources_list.html', context)
    
    # Default view: show folders + unfiled sources
    folders = SourceFolder.objects.filter(user=target_user).order_by('order', 'name')
    unfiled_sources = ContentSource.objects.filter(user=target_user, folder__isnull=True).order_by('order', '-created_at')
    
    context = {
        'sources': None,
        'user_grouped_sources': None,
        'selected_user': selected_user,
        'folders': folders,
        'selected_folder': None,
        'unfiled_sources': unfiled_sources,
    }
    
    return render(request, 'core/sources_list.html', context)


@login_required
def source_add(request):
    """
    Add a new content source (Notion page, URL, etc.)
    """
    if request.method == 'POST':
        name = request.POST.get('name')
        source_type = request.POST.get('source_type', 'notion')
        external_id = request.POST.get('external_id', '')
        content_raw = request.POST.get('content_raw', '')
        folder_id = request.POST.get('folder', '')
        
        # Resolve folder
        folder = None
        if folder_id:
            folder = SourceFolder.objects.filter(pk=folder_id, user=request.user).first()
        
        # Validate User assignment
        source = ContentSource(
            user=request.user,
            name=name,
            source_type=source_type,
            external_id=external_id,
            folder=folder,
        )

        # Handle text content
        if source_type == 'text':
            source.content_raw = content_raw
            source.content_parsed = content_raw

        # Handle File Uploads
        if source_type in ['pdf', 'docx']:
            if not request.FILES.get('file'):
                messages.error(request, "Please upload a valid file for PDF/Word sources.")
                folders = SourceFolder.objects.filter(user=request.user)
                return render(request, 'core/source_add.html', {'folders': folders})
                
            uploaded_file = request.FILES['file']
            source.file = uploaded_file
            
            try:
                # Text Extraction Logic
                extracted_text = ""
                
                if source_type == 'pdf':
                    import pypdf
                    reader = pypdf.PdfReader(uploaded_file)
                    for page in reader.pages:
                        extracted_text += page.extract_text() + "\n"
                        
                elif source_type == 'docx':
                    import docx
                    doc = docx.Document(uploaded_file)
                    for para in doc.paragraphs:
                        extracted_text += para.text + "\n"
                
                source.content_raw = extracted_text
                source.content_parsed = extracted_text
                source.last_synced = timezone.now()
                
            except Exception as e:
                messages.error(request, f"Error reading file: {e}")
                folders = SourceFolder.objects.filter(user=request.user)
                return render(request, 'core/source_add.html', {'folders': folders})

        source.save()
        
        messages.success(request, f'Source "{name}" added successfully!')
        return redirect('core:source_list')
    
    folders = SourceFolder.objects.filter(user=request.user)
    return render(request, 'core/source_add.html', {'folders': folders})


@login_required
def source_detail(request, pk):
    """
    View source details with role-based access control
    """
    active_role = request.session.get('active_role', 'student')
    
    if active_role in ['admin', 'reviewer']:
        source = get_object_or_404(ContentSource, pk=pk)
    else:
        source = get_object_or_404(ContentSource, pk=pk, user=request.user)
    
    context = {
        'source': source,
    }
    
    return render(request, 'core/source_detail.html', context)


@login_required
def source_sync(request, pk):
    """
    Sync content from external source (Notion, URL, etc.)
    """
    source = get_object_or_404(ContentSource, pk=pk, user=request.user)
    
    try:
        content = ""
        
        if source.source_type == 'notion':
            from integrations.notion_client import NotionClient
            client = NotionClient()
            content = client.get_page_content(source.external_id)
            
        elif source.source_type == 'url':
            from integrations.url_client import UrlClient
            client = UrlClient()
            content = client.fetch_content(source.external_id)
            
        else:
            messages.info(request, "This source type cannot be synced automatically.")
            return redirect('core:source_detail', pk=pk)
            
        source.content_raw = content
        source.content_parsed = content  # TODO: Implement proper parsing
        source.last_synced = timezone.now()
        source.save()
        
        messages.success(request, f'Successfully synced "{source.name}"!')
        
    except Exception as e:
        messages.error(request, f'Error syncing source: {str(e)}')
    
    return redirect('core:source_detail', pk=pk)


@login_required
def source_delete(request, pk):
    """
    Delete a content source
    """
    source = get_object_or_404(ContentSource, pk=pk)
    name = source.name
    source.delete()
    
    messages.success(request, f'Source "{name}" deleted.')
    return redirect('core:source_list')


@login_required
def student_detail(request, user_id):
    """
    Detailed view of a student's progress for Reviewers.
    """
    if not request.user.profile.can_review:
        messages.error(request, "Permission denied.")
        return redirect('core:dashboard')
        
    student = get_object_or_404(User, id=user_id)
    profile = student.profile
    
    # Check if this student is assigned to this reviewer (optional strictness)
    # if profile.assigned_reviewer != request.user and not request.user.profile.is_L3:
    #     messages.warning(request, "This student is not assigned to you.")
    
    # 1. Sources
    sources = ContentSource.objects.filter(user=student).order_by('-created_at')
    
    # 2. Quizzes (Self-Practice)
    quizzes = Quiz.objects.filter(user=student).order_by('-created_at')
    
    # 3. Exams (Assigned)
    exams = Exam.objects.filter(assignee=student).order_by('-assigned_at')
    
    # Stats
    avg_quiz_score = QuizAttempt.objects.filter(user=student).aggregate(Avg('score'))['score__avg'] or 0
    avg_exam_score = exams.filter(status__in=['graded', 'completed']).aggregate(Avg('score'))['score__avg'] or 0
    
    # Round for display
    avg_quiz_score = int(round(avg_quiz_score))
    avg_exam_score = int(round(avg_exam_score))
    
    context = {
        'student': student,
        'profile': profile,
        'sources': sources,
        'quizzes': quizzes,
        'exams': exams,
        'avg_quiz_score': avg_quiz_score,
        'avg_exam_score': avg_exam_score,
    }
    
    return render(request, 'core/student_detail.html', context)

@login_required
def student_list(request):
    """
    List of all assigned students for the reviewer
    """
    # For now, just show all L1 students. In real app, filter by assignment.
    # We can reuse the logic from dashboard
    my_students = User.objects.filter(profile__assigned_reviewer=request.user).select_related('profile').annotate(
        quiz_count=Count('quizattempt'),
        avg_score=Avg('quizattempt__score')
    ).order_by('username')
    
    return render(request, 'core/student_list.html', {
        'my_students': my_students
    })




@login_required
@require_POST
def source_reorder(request):
    """
    Update the order of content sources based on drag-and-drop
    """
    try:
        data = json.loads(request.body)
        source_ids = data.get('order', [])
        
        # Security check: ensure user owns these sources
        user_sources = list(ContentSource.objects.filter(user=request.user).values_list('id', flat=True))
        
        sources_to_update = []
        for index, source_id in enumerate(source_ids):
            try:
                s_id = int(source_id)
            except ValueError:
                continue
                
            if s_id in user_sources:
                sources_to_update.append(ContentSource(id=s_id, order=index))
        
        if sources_to_update:
            ContentSource.objects.bulk_update(sources_to_update, ['order'])
            
        return JsonResponse({'success': True})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def source_edit(request, pk):
    """
    Edit a content source (rename and assign folder)
    """
    source = get_object_or_404(ContentSource, pk=pk, user=request.user)
    
    if request.method == 'POST':
        new_name = request.POST.get('name')
        folder_id = request.POST.get('folder', '')
        
        if new_name:
            source.name = new_name
        
        if folder_id == '':
            source.folder = None
        else:
            folder = SourceFolder.objects.filter(pk=folder_id, user=request.user).first()
            source.folder = folder
        
        source.save()
        messages.success(request, 'Source updated successfully.')
        return redirect('core:source_list')
    
    folders = SourceFolder.objects.filter(user=request.user)
    return render(request, 'core/source_edit.html', {
        'source': source,
        'folders': folders,
    })


@login_required
def folder_create(request):
    """
    Create a new folder for organizing sources
    """
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        color = request.POST.get('color', '#6366f1')
        icon = request.POST.get('icon', '📁')
        
        if not name:
            messages.error(request, 'Folder name is required.')
            return redirect('core:source_list')
        
        if SourceFolder.objects.filter(user=request.user, name=name).exists():
            messages.error(request, f'Folder "{name}" already exists.')
            return redirect('core:source_list')
        
        SourceFolder.objects.create(
            user=request.user,
            name=name,
            color=color,
            icon=icon,
        )
        messages.success(request, f'Folder "{name}" created!')
        return redirect('core:source_list')
    
    FOLDER_ICONS = ['📁', '📚', '🔒', '🌐', '💻', '🔧', '📊', '🎓', '🧪', '⚡', '🔐', '📡', '🛡️', '🖥️', '📝', '🎯']
    return render(request, 'core/folder_form.html', {
        'action': 'create',
        'colors': SourceFolder.FOLDER_COLORS,
        'icons': FOLDER_ICONS,
    })


@login_required
def folder_edit(request, pk):
    """
    Edit an existing folder
    """
    folder = get_object_or_404(SourceFolder, pk=pk, user=request.user)
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        color = request.POST.get('color', folder.color)
        icon = request.POST.get('icon', folder.icon)
        
        if name:
            # Check for duplicate name (excluding self)
            if SourceFolder.objects.filter(user=request.user, name=name).exclude(pk=pk).exists():
                messages.error(request, f'Folder "{name}" already exists.')
                return redirect('core:folder_edit', pk=pk)
            folder.name = name
        
        folder.color = color
        folder.icon = icon
        folder.save()
        messages.success(request, f'Folder "{folder.name}" updated!')
        return redirect('core:source_list')
    
    FOLDER_ICONS = ['📁', '📚', '🔒', '🌐', '💻', '🔧', '📊', '🎓', '🧪', '⚡', '🔐', '📡', '🛡️', '🖥️', '📝', '🎯']
    return render(request, 'core/folder_form.html', {
        'action': 'edit',
        'folder': folder,
        'colors': SourceFolder.FOLDER_COLORS,
        'icons': FOLDER_ICONS,
    })


@login_required
def folder_delete(request, pk):
    """
    Delete a folder (sources inside become unfiled)
    """
    folder = get_object_or_404(SourceFolder, pk=pk, user=request.user)
    name = folder.name
    # Sources inside this folder become "unfiled" (folder=None)
    folder.sources.update(folder=None)
    folder.delete()
    messages.success(request, f'Folder "{name}" deleted. Sources moved to unfiled.')
    return redirect('core:source_list')


@login_required
@require_POST
def source_move_folder(request):
    """
    Move a source to a different folder (AJAX)
    """
    try:
        data = json.loads(request.body)
        source_id = data.get('source_id')
        folder_id = data.get('folder_id')  # None or '' for unfiled
        
        source = get_object_or_404(ContentSource, pk=source_id, user=request.user)
        
        if folder_id:
            folder = get_object_or_404(SourceFolder, pk=folder_id, user=request.user)
            source.folder = folder
        else:
            source.folder = None
        
        source.save()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

def register(request):
    """
    User registration view with Email Activation
    """
    if request.user.is_authenticated:
        return redirect('core:dashboard')
        
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if not email:
            messages.error(request, "Email is required.")
        elif User.objects.filter(username=email).exists():
            messages.error(request, "An account with this email already exists.")
        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")
        elif len(password) < 8:
            messages.error(request, "Password must be at least 8 characters.")
        else:
            try:
                user = User.objects.create_user(username=email, email=email, password=password)
                user.is_active = True # We use is_approved flag to gate dashboard access
                user.save()
                
                UserProfile.objects.create(user=user, tier='L1', is_approved=False)
                
                # Generate activation token
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                
                activation_link = request.build_absolute_uri(
                    f'/accounts/activate/{uid}/{token}/'
                )
                
                # Send Activation Email
                send_mail(
                    'Activate Your PELITA Account',
                    f'Hello,\n\nWelcome to PELITA! Please click the link below to verify your email and activate your account:\n\n{activation_link}\n\nIf you did not register for this account, please ignore this email.',
                    None,
                    [email],
                    fail_silently=True,
                )
                
                return render(request, 'registration/register_done.html', {'email': email})
            except Exception as e:
                messages.error(request, f"Error: {e}")
                
    return render(request, 'registration/register.html')

def activate(request, uidb64, token):
    """
    Confirm email and activate user account
    """
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        # Mark as approved (email verified)
        profile = user.profile
        profile.is_approved = True
        profile.save()
        
        login(request, user)
        messages.success(request, "Your email has been verified and your account is now active!")
        return redirect('core:dashboard')
    else:
        return render(request, 'registration/activation_invalid.html')
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm

@login_required
def profile_settings(request):
    """
    User profile settings: Language and Password management
    """
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_profile':
            # Update Language and Username
            language = request.POST.get('language')
            username = request.POST.get('username')
            
            if username and username != request.user.username:
                if User.objects.filter(username=username).exclude(pk=request.user.pk).exists():
                    messages.error(request, 'Username already taken.')
                else:
                    request.user.username = username
                    request.user.save()
            
            if language in ['id', 'en']:
                request.user.profile.language_preference = language
                request.user.profile.save()
                
            messages.success(request, 'Profile updated successfully.')
            return redirect('core:profile_settings')
            
        elif action == 'change_password':
            form = PasswordChangeForm(request.user, request.POST)
            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)  # Keep the user logged in
                messages.success(request, 'Your password was successfully updated!')
                return redirect('core:profile_settings')
            else:
                for error in list(form.errors.values()):
                    messages.error(request, error)
    else:
        form = PasswordChangeForm(request.user)

    user_lang = request.user.profile.language_preference if hasattr(request.user, 'profile') else 'id'

    context = {
        'password_form': form,
        'user_lang': user_lang,
    }
    
    return render(request, 'core/profile.html', context)
