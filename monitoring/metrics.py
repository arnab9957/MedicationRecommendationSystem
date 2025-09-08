from prometheus_client import Counter, Histogram, Gauge, generate_latest
from flask import request, g
import time
from functools import wraps

# Metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])
PREDICTION_ACCURACY = Gauge('prediction_accuracy', 'Model prediction accuracy')
PREDICTION_COUNT = Counter('predictions_total', 'Total predictions made', ['model', 'confidence_level'])
USER_SATISFACTION = Gauge('user_satisfaction_score', 'Average user satisfaction score')
ACTIVE_USERS = Gauge('active_users', 'Number of active users')
DATABASE_CONNECTIONS = Gauge('database_connections', 'Active database connections')
CACHE_HIT_RATE = Gauge('cache_hit_rate', 'Cache hit rate percentage')

class MetricsCollector:
    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        app.before_request(self.before_request)
        app.after_request(self.after_request)
        app.add_url_rule('/metrics', 'metrics', self.metrics_endpoint)
    
    def before_request(self):
        g.start_time = time.time()
    
    def after_request(self, response):
        if hasattr(g, 'start_time'):
            duration = time.time() - g.start_time
            REQUEST_DURATION.labels(
                method=request.method,
                endpoint=request.endpoint or 'unknown'
            ).observe(duration)
            
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.endpoint or 'unknown',
                status=response.status_code
            ).inc()
        
        return response
    
    def metrics_endpoint(self):
        return generate_latest(), 200, {'Content-Type': 'text/plain; charset=utf-8'}

def track_prediction(confidence_level='medium'):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            result = f(*args, **kwargs)
            PREDICTION_COUNT.labels(
                model='enhanced_predictor',
                confidence_level=confidence_level
            ).inc()
            return result
        return decorated_function
    return decorator

def update_accuracy_metric(accuracy):
    PREDICTION_ACCURACY.set(accuracy)

def update_satisfaction_metric(score):
    USER_SATISFACTION.set(score)

def update_cache_metrics(hit_rate):
    CACHE_HIT_RATE.set(hit_rate)
