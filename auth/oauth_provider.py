from flask import request, redirect, url_for, session, jsonify
from authlib.integrations.flask_client import OAuth
from auth.jwt_auth import JWTAuth, UserRole
from audit.logger import HIPAAAuditLogger, AuditEvent
import os

class OAuth2Provider:
    def __init__(self, app):
        self.oauth = OAuth(app)
        self.jwt_auth = JWTAuth(app.config['SECRET_KEY'])
        self.audit_logger = HIPAAAuditLogger()
        
        # Configure Google OAuth
        self.google = self.oauth.register(
            name='google',
            client_id=os.getenv('GOOGLE_CLIENT_ID'),
            client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
            server_metadata_url='https://accounts.google.com/.well-known/openid_configuration',
            client_kwargs={'scope': 'openid email profile'}
        )
    
    def login(self):
        redirect_uri = url_for('oauth_callback', _external=True)
        return self.google.authorize_redirect(redirect_uri)
    
    def callback(self):
        try:
            token = self.google.authorize_access_token()
            user_info = token.get('userinfo')
            
            if user_info:
                user_role = self._determine_user_role(user_info['email'])
                jwt_token = self.jwt_auth.generate_token(
                    user_info['sub'], 
                    user_role, 
                    mfa_verified=False
                )
                
                self.audit_logger.log_event(
                    AuditEvent.LOGIN, 
                    user_info['sub'],
                    {'email': user_info['email'], 'role': user_role.value}
                )
                
                return jsonify({'token': jwt_token, 'requires_mfa': True})
            
        except Exception as e:
            self.audit_logger.log_event(AuditEvent.FAILED_AUTH, details={'error': str(e)})
            return jsonify({'error': 'Authentication failed'}), 401
    
    def _determine_user_role(self, email):
        # Simple role determination - enhance based on your needs
        if email.endswith('@hospital.com'):
            return UserRole.PROVIDER
        elif email.endswith('@admin.com'):
            return UserRole.ADMIN
        return UserRole.PATIENT
