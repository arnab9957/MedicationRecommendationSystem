from flask import jsonify, request, g
from functools import wraps
import traceback
from audit.logger import HIPAAAuditLogger, AuditEvent
from enum import Enum

class ErrorType(Enum):
    VALIDATION_ERROR = "validation_error"
    AUTHENTICATION_ERROR = "authentication_error"
    AUTHORIZATION_ERROR = "authorization_error"
    SYSTEM_ERROR = "system_error"
    DATA_ERROR = "data_error"

class SecureErrorHandler:
    def __init__(self):
        self.audit_logger = HIPAAAuditLogger()
    
    def handle_error(self, error_type: ErrorType, message: str, details: dict = None):
        user_id = getattr(g, 'user_id', 'anonymous')
        
        # Log error for audit
        self.audit_logger.log_event(
            AuditEvent.FAILED_AUTH if error_type in [ErrorType.AUTHENTICATION_ERROR, ErrorType.AUTHORIZATION_ERROR] else AuditEvent.DATA_ACCESS,
            user_id,
            {
                'error_type': error_type.value,
                'message': message,
                'details': details or {},
                'endpoint': request.endpoint if request else None
            }
        )
        
        # Return sanitized error response
        if error_type == ErrorType.VALIDATION_ERROR:
            return jsonify({'error': 'Invalid input provided'}), 400
        elif error_type == ErrorType.AUTHENTICATION_ERROR:
            return jsonify({'error': 'Authentication required'}), 401
        elif error_type == ErrorType.AUTHORIZATION_ERROR:
            return jsonify({'error': 'Insufficient permissions'}), 403
        elif error_type == ErrorType.DATA_ERROR:
            return jsonify({'error': 'Data processing error'}), 422
        else:
            return jsonify({'error': 'Internal server error'}), 500

def secure_endpoint(f):
    """Decorator for secure error handling on endpoints"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        error_handler = SecureErrorHandler()
        try:
            return f(*args, **kwargs)
        except ValueError as e:
            return error_handler.handle_error(
                ErrorType.VALIDATION_ERROR, 
                str(e), 
                {'function': f.__name__}
            )
        except PermissionError as e:
            return error_handler.handle_error(
                ErrorType.AUTHORIZATION_ERROR, 
                str(e),
                {'function': f.__name__}
            )
        except Exception as e:
            return error_handler.handle_error(
                ErrorType.SYSTEM_ERROR,
                "Unexpected error occurred",
                {'function': f.__name__, 'error_class': e.__class__.__name__}
            )
    return decorated_function
