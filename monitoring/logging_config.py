import logging
import json
from datetime import datetime
from flask import request, g
import os

class StructuredFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add request context if available
        if hasattr(g, 'request_id'):
            log_entry['request_id'] = g.request_id
        
        if request:
            log_entry['request'] = {
                'method': request.method,
                'path': request.path,
                'remote_addr': request.remote_addr,
                'user_agent': request.headers.get('User-Agent', '')
            }
        
        # Add extra fields
        if hasattr(record, 'extra_fields'):
            log_entry.update(record.extra_fields)
        
        return json.dumps(log_entry)

class HIPAALogger:
    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        # Configure structured logging
        formatter = StructuredFormatter()
        
        # File handler for application logs
        file_handler = logging.FileHandler('/app/logs/application.log')
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.INFO)
        
        # Separate handler for audit logs
        audit_handler = logging.FileHandler('/app/logs/audit.log')
        audit_handler.setFormatter(formatter)
        audit_handler.setLevel(logging.INFO)
        
        # Console handler for development
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(logging.DEBUG if app.debug else logging.INFO)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)
        
        # Configure audit logger
        audit_logger = logging.getLogger('audit')
        audit_logger.addHandler(audit_handler)
        audit_logger.propagate = False
        
        app.logger.addHandler(file_handler)
        app.logger.addHandler(console_handler)
    
    @staticmethod
    def log_phi_access(user_id, data_type, action, success=True):
        audit_logger = logging.getLogger('audit')
        audit_logger.info('PHI Access', extra={
            'extra_fields': {
                'event_type': 'phi_access',
                'user_id': user_id,
                'data_type': data_type,
                'action': action,
                'success': success,
                'compliance': 'HIPAA'
            }
        })
    
    @staticmethod
    def log_prediction(user_id, symptoms, prediction, confidence):
        audit_logger = logging.getLogger('audit')
        audit_logger.info('Medical Prediction', extra={
            'extra_fields': {
                'event_type': 'prediction',
                'user_id': user_id,
                'symptom_count': len(symptoms),
                'prediction': prediction,
                'confidence': confidence
            }
        })
    
    @staticmethod
    def log_security_event(event_type, user_id=None, details=None):
        audit_logger = logging.getLogger('audit')
        audit_logger.warning('Security Event', extra={
            'extra_fields': {
                'event_type': 'security',
                'security_event': event_type,
                'user_id': user_id,
                'details': details or {}
            }
        })
