# account/middleware.py

# account/middleware.py

from django.utils import timezone
from django.shortcuts import redirect
from django.contrib import messages
from django.conf import settings
import datetime


class AutoLogoutMiddleware:
    """
    Middleware that automatically logs out inactive users after 10 minutes.
    Must be placed AFTER AuthenticationMiddleware.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # ✅ Skip for non-authenticated users
        if not request.user.is_authenticated:
            response = self.get_response(request)
            return response
        
        # ✅ Skip for admin, static, media URLs
        skip_urls = ['/admin/', '/static/', '/media/', '/account/login/', '/account/logout/']
        for url in skip_urls:
            if request.path.startswith(url):
                response = self.get_response(request)
                return response
        
        # ✅ Check session expiry
        last_activity = request.session.get('last_activity')
        now = timezone.now()
        
        if last_activity:
            # Convert string to datetime if needed
            if isinstance(last_activity, str):
                last_activity = datetime.datetime.fromisoformat(last_activity)
            
            # Calculate inactive time
            inactive_seconds = (now - last_activity).total_seconds()
            
            # ✅ Check if inactive time exceeds SESSION_COOKIE_AGE
            if inactive_seconds > settings.SESSION_COOKIE_AGE:
                from django.contrib.auth import logout
                logout(request)
                request.session.flush()
                messages.warning(request, 'You have been logged out due to inactivity (10 minutes).')
                return redirect('account:user_login')
        
        # ✅ Update last activity time
        request.session['last_activity'] = now.isoformat()
        
        # ✅ Process request
        response = self.get_response(request)
        return response