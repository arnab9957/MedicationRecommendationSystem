import logging
import json
from datetime import datetime
from flask import request, g
from enum import Enum

class AuditEvent(Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    PREDICTION_REQUEST = "prediction_request"
    DATA_ACCESS = "data_access"
    FAILED_AUTH = "failed_auth"

class HIPAAAuditLogger:
    def __init__(self, log_file: str = "logs/hipaa_audit.log"):
        self.logger = logging.getLogger('hipaa_audit')
        self.logger.setLevel(logging.INFO)
        
        handler = logging.FileHandler(log_file)
        formatter = logging.Formatter('%(asctime)s - %(message)s')
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def log_event(self, event: AuditEvent, user_id: str = None, details: dict = None):
        audit_record = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event.value,
            'user_id': user_id or getattr(g, 'user_id', 'anonymous'),
            'ip_address': request.remote_addr if request else None,
            'user_agent': request.headers.get('User-Agent') if request else None,
            'details': details or {}
        }
        
        self.logger.info(json.dumps(audit_record))
    
    def log_phi_access(self, user_id: str, data_type: str, record_count: int = 1):
        self.log_event(
            AuditEvent.DATA_ACCESS,
            user_id,
            {
                'data_type': data_type,
                'record_count': record_count,
                'access_granted': True
            }
        )
