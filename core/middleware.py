from django.utils import translation
from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings

class UserLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            user_lang = request.user.profile.language_preference
            # Django expects standard language codes. 
            # Our profile might use 'id' or 'en'
            lang_code = 'id' if user_lang == 'id' else 'en'
            translation.activate(lang_code)
            request.LANGUAGE_CODE = translation.get_language()
        else:
            translation.deactivate()

        response = self.get_response(request)
        translation.deactivate()
        return response

class RoleSelectionMiddleware:
    """
    Forces users with multiple roles to select a role before accessing the app.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            if request.user.profile.can_review:
                active_role = request.session.get('active_role')
                if not active_role:
                    allowed_paths = [
                        reverse('core:select_role'),
                        reverse('core:switch_role'),
                        '/accounts/logout/',
                        '/admin/',
                        settings.STATIC_URL,
                        settings.MEDIA_URL,
                    ]
                    
                    is_allowed = any(request.path.startswith(path) for path in allowed_paths)
                    
                    if not is_allowed:
                        return redirect('core:select_role')
                        
        return self.get_response(request)
