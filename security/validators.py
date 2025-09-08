import re
from flask import request, abort
from functools import wraps

class SecurityValidator:
    @staticmethod
    def validate_symptoms(symptoms_input: str) -> bool:
        if not symptoms_input or len(symptoms_input) > 500:
            return False
        # Allow only letters, spaces, commas, underscores
        pattern = r'^[a-zA-Z\s,_]+$'
        return bool(re.match(pattern, symptoms_input))
    
    @staticmethod
    def sanitize_input(text: str) -> str:
        if not text:
            return ""
        # Remove potential XSS characters
        text = re.sub(r'[<>"\']', '', text)
        return text.strip()

def security_headers(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        response = f(*args, **kwargs)
        if hasattr(response, 'headers'):
            response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' cdn.jsdelivr.net cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline' cdn.jsdelivr.net cdnjs.cloudflare.com fonts.googleapis.com; font-src fonts.gstatic.com"
            response.headers['X-Frame-Options'] = 'DENY'
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        return response
    return decorated_function
