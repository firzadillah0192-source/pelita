from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils.crypto import get_random_string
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
        username = request.POST.get('username')
        email = request.POST.get('email')
        tier = request.POST.get('tier')
        auto_pass = request.POST.get('auto_generate_password') == 'on'
        password = request.POST.get('password')
        
        if auto_pass:
            password = get_random_string(12)
            
        try:
            user = User.objects.create_user(username=username, email=email, password=password)
            profile = UserProfile.objects.create(user=user, tier=tier)
            
            if auto_pass:
                profile.auto_password = password
                profile.save()
            
            msg = f"User {username} created."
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
        tier = request.POST.get('tier')
        reviewer_id = request.POST.get('reviewer')
        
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
