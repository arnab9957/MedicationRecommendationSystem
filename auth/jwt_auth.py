import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app
from enum import Enum

class UserRole(Enum):
    PATIENT = "patient"
    PROVIDER = "provider"
    ADMIN = "admin"

class JWTAuth:
    def __init__(self, secret_key: str):
        self.secret_key = secret_key
    
    def generate_token(self, user_id: str, role: UserRole, mfa_verified: bool = False):
        payload = {
            'user_id': user_id,
            'role': role.value,
            'mfa_verified': mfa_verified,
            'exp': datetime.utcnow() + timedelta(hours=24),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token: str):
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

def require_auth(required_role: UserRole = None):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = request.headers.get('Authorization')
            if not token or not token.startswith('Bearer '):
                return jsonify({'error': 'Token required'}), 401
            
            auth = JWTAuth(current_app.config['SECRET_KEY'])
            payload = auth.verify_token(token[7:])
            
            if not payload:
                return jsonify({'error': 'Invalid token'}), 401
            
            if required_role and payload['role'] != required_role.value:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            request.user = payload
            return f(*args, **kwargs)
        return decorated
    return decorator
