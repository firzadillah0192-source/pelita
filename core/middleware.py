from django.utils import translation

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
