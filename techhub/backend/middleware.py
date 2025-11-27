from django.contrib.sessions.backends.db import SessionStore

class SeparateAdminSessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        is_admin = request.path.startswith('/admin/')
        cookie_name = 'admin_sessionid' if is_admin else 'sessionid'
        
        session_key = request.COOKIES.get(cookie_name)
        request.session = SessionStore(session_key=session_key) if session_key else SessionStore()
        
        response = self.get_response(request)
        
        if hasattr(request.session, 'session_key') and request.session.session_key:
            response.set_cookie(
                key=cookie_name,
                value=request.session.session_key,
                max_age=1209600,
                httponly=True,
            )
        
        return response