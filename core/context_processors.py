def role_context(request):
    """
    Provides role-related variables to all templates based on the session.
    """
    if not request.user.is_authenticated:
        return {}
    
    active_role = request.session.get('active_role')
    is_role_selected = active_role is not None
    
    # Staff view includes both Reviewer and Admin roles
    is_staff_view = active_role in ['reviewer', 'admin']
    is_admin_view = active_role == 'admin'
    is_reviewer_view = active_role == 'reviewer'
    
    return {
        'active_role': active_role,
        'is_role_selected': is_role_selected,
        'is_staff_view': is_staff_view,
        'is_admin_view': is_admin_view,
        'is_reviewer_view': is_reviewer_view,
    }
