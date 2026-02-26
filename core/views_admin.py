from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils.crypto import get_random_string
from django.core.mail import send_mail
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import UserProfile
from django.utils.crypto import get_random_string
from .models import UserProfile

def is_admin(user):
    return user.is_authenticated and hasattr(user, 'profile') and user.profile.is_L3

@login_required
@user_passes_test(is_admin)
def admin_user_list(request):
    users = User.objects.select_related('profile').all().order_by('profile__tier', 'username')
    return render(request, 'core/admin/user_list.html', {'users': users})

@login_required
@user_passes_test(is_admin)
def admin_user_create(request):
    if request.method == 'POST':
        # Custom logic to handle auto-pass
        email = request.POST.get('email')
        tier = request.POST.get('tier')
        auto_pass = request.POST.get('auto_generate_password') == 'on'
        password = request.POST.get('password')
        
        if not email:
            messages.error(request, "Email is required.")
            return redirect('core:admin_user_create')
            
        if auto_pass:
            password = get_random_string(12)
            
        try:
            # Use email as username
            user = User.objects.create_user(username=email, email=email, password=password)
            profile = UserProfile.objects.create(user=user, tier=tier, is_approved=True)
            
            if auto_pass:
                profile.auto_password = password
                profile.save()
            
            msg = f"User {email} created."
            if auto_pass:
                msg += f" Password: {password}"
                
            messages.success(request, msg)
            return redirect('core:admin_user_list')
        except Exception as e:
            messages.error(request, f"Error creating user: {e}")
            
    return render(request, 'core/admin/user_form.html', {
        'tiers': UserProfile.TIER_CHOICES
    })

@login_required
@user_passes_test(is_admin)
def admin_user_edit(request, user_id):
    user_to_edit = get_object_or_404(User, id=user_id)
    # logic to edit...
    # implementing basic save for tier/reviewer logic inline for speed
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        tier = request.POST.get('tier')
        reviewer_id = request.POST.get('reviewer')
        
        if username:
            user_to_edit.username = username
        if email:
            user_to_edit.email = email
        user_to_edit.save()
        
        # Password Management
        new_password = request.POST.get('new_password')
        do_regenerate = request.POST.get('regenerate_password') == 'on'
        
        profile = user_to_edit.profile
        profile.tier = tier
        
        if do_regenerate:
            gen_pass = get_random_string(12)
            user_to_edit.set_password(gen_pass)
            user_to_edit.save()
            profile.auto_password = gen_pass
            messages.info(request, f"Password regenerated: {gen_pass}")
        elif new_password:
            user_to_edit.set_password(new_password)
            user_to_edit.save()
            # Store the manually set password so admin can view/share it later
            profile.auto_password = new_password 
            messages.info(request, "Password updated manually and stored for reference.")

        if reviewer_id:
            profile.assigned_reviewer_id = reviewer_id
        else:
            profile.assigned_reviewer = None
        profile.save()
        
        messages.success(request, f"User {user_to_edit.username} updated.")
        return redirect('core:admin_user_list')

    reviewers = User.objects.filter(profile__tier__in=['L2', 'L3']).exclude(id=user_to_edit.id)
    
    # Pre-calculate selected states to avoid template syntax errors from formatter
    tier_choices = []
    for code, label in UserProfile.TIER_CHOICES:
        tier_choices.append({
            'code': code,
            'label': label,
            'is_selected': user_to_edit.profile.tier == code
        })
        
    reviewer_choices = []
    for r in reviewers:
        reviewer_choices.append({
            'user': r,
            'is_selected': user_to_edit.profile.assigned_reviewer_id == r.id
        })
    
    return render(request, 'core/admin/user_edit.html', {
        'target_user': user_to_edit,
        'tier_choices': tier_choices,
        'reviewer_choices': reviewer_choices
    })

@login_required
@user_passes_test(is_admin)
def admin_approve_user(request, user_id):
    user_to_approve = get_object_or_404(User, id=user_id)
    profile = user_to_approve.profile
    profile.is_approved = True
    profile.save()
    
    # Notify user via email
    send_mail(
        'Account Approved - Welcome to PELITA',
        f'Hello {user_to_approve.username},\n\nGood news! Your account has been approved by our administrator. You can now log in and start your learning journey.\n\nLogin here: {request.build_absolute_uri("/")}',
        None,
        [user_to_approve.email],
        fail_silently=True,
    )
    
    messages.success(request, f"User {user_to_approve.username} has been approved.")
    return redirect('core:admin_user_list')

@login_required
@user_passes_test(is_admin)
def admin_user_delete(request, user_id):
    user_to_delete = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        if user_to_delete.is_superuser:
            messages.error(request, "Cannot delete a superuser.")
        else:
            username = user_to_delete.username
            user_to_delete.delete()
            messages.success(request, f"User {username} has been successfully deleted.")
            
    return redirect('core:admin_user_list')

@login_required
@user_passes_test(is_admin)
def admin_support_list(request):
    from .models import SupportTicket
    tickets = SupportTicket.objects.all().order_by('-created_at')
    return render(request, 'core/admin/support_list.html', {'tickets': tickets})

@login_required
@user_passes_test(is_admin)
def admin_support_detail(request, ticket_id):
    from .models import SupportTicket, SupportMessage
    ticket = get_object_or_404(SupportTicket, id=ticket_id)
    
    if request.method == 'POST':
        message_body = request.POST.get('message', '').strip()
        status = request.POST.get('status')
        attachment = request.FILES.get('attachment')
        
        if status and status in ['open', 'replied', 'closed']:
            ticket.status = status
            ticket.save()
            
        if message_body or attachment:
            SupportMessage.objects.create(
                ticket=ticket,
                sender=request.user,
                message=message_body,
                attachment=attachment
            )
            # Default to replied if admin replies
            if ticket.status == 'open':
                ticket.status = 'replied'
                ticket.save()
            messages.success(request, "Reply sent.")
            
        return redirect('core:admin_support_detail', ticket_id=ticket.id)
        
    messages_qs = ticket.messages.all().order_by('created_at')
    return render(request, 'core/admin/support_detail.html', {
        'ticket': ticket,
        'chat_messages': messages_qs
    })

@login_required
@user_passes_test(is_admin)
def chatbot_flow_builder(request):
    return render(request, 'core/admin/chatbot_builder.html')

@login_required
@user_passes_test(is_admin)
@require_http_methods(["GET", "POST"])
def chatbot_flow_api(request):
    from .models import ChatFlowStep, ChatFlowOption
    import json
    
    if request.method == "GET":
        steps = ChatFlowStep.objects.all()
        data = []
        for step in steps:
            options = []
            for opt in step.options.all():
                options.append({
                    'id': opt.id,
                    'label': opt.label,
                    'next_step_id': opt.next_step_id
                })
            data.append({
                'id': step.id,
                'title': step.title,
                'bot_message': step.bot_message,
                'is_start': step.is_start,
                'is_form': step.is_form,
                'form_fields': step.form_fields or [],
                'options': options
            })
        return JsonResponse({'steps': data})
        
    elif request.method == "POST":
        try:
            payload = json.loads(request.body)
            steps_data = payload.get('steps', [])
            
            # Since this is a full sync, clear all existing and recreate
            # Or intelligently update. For simple visual builder, reconstruct everything.
            # But IDs might change, breaking links. So we must map old IDs to new or update existing.
            
            # Phase 1: Create or Update Steps
            id_mapping = {} # old_id/temp_id -> new_django_id
            
            for s_data in steps_data:
                s_id = s_data.get('id')
                # If s_id is a string like "temp-123", it's new
                if isinstance(s_id, int):
                    step = ChatFlowStep.objects.get(id=s_id)
                    step.title = s_data.get('title')
                    step.bot_message = s_data.get('bot_message')
                    step.is_start = s_data.get('is_start', False)
                    step.is_form = s_data.get('is_form', False)
                    step.form_fields = s_data.get('form_fields', [])
                    step.save()
                    id_mapping[s_id] = step.id
                else:
                    step = ChatFlowStep.objects.create(
                        title=s_data.get('title'),
                        bot_message=s_data.get('bot_message'),
                        is_start=s_data.get('is_start', False),
                        is_form=s_data.get('is_form', False),
                        form_fields=s_data.get('form_fields', [])
                    )
                    id_mapping[s_id] = step.id
            
            # Delete steps that are not in the payload
            active_ids = [v for k,v in id_mapping.items()]
            ChatFlowStep.objects.exclude(id__in=active_ids).delete()
            
            # Phase 2: Recreate all options (easier than syncing)
            ChatFlowOption.objects.all().delete()
            
            for s_data in steps_data:
                parent_id = id_mapping[s_data.get('id')]
                step_obj = ChatFlowStep.objects.get(id=parent_id)
                for opt in s_data.get('options', []):
                    next_id = opt.get('next_step_id')
                    if next_id in id_mapping:
                        real_next_id = id_mapping[next_id]
                        next_step_obj = ChatFlowStep.objects.filter(id=real_next_id).first()
                        if next_step_obj:
                            ChatFlowOption.objects.create(
                                step=step_obj,
                                label=opt.get('label'),
                                next_step=next_step_obj
                            )
            
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
