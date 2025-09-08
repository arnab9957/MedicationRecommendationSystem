from flask import Flask, request, jsonify
import requests
import os
import redis
import time
from functools import wraps

app = Flask(__name__)

# Service URLs
ML_SERVICE_URL = os.getenv('ML_SERVICE_URL', 'http://localhost:5001')
USER_SERVICE_URL = os.getenv('USER_SERVICE_URL', 'http://localhost:5002')
RECOMMENDATION_SERVICE_URL = os.getenv('RECOMMENDATION_SERVICE_URL', 'http://localhost:5003')

# Redis for rate limiting
try:
    redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
except:
    redis_client = None

def rate_limit(max_requests=60, window=60):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not redis_client:
                return f(*args, **kwargs)
            
            client_ip = request.remote_addr
            key = f"rate_limit:{client_ip}"
            
            try:
                current = redis_client.get(key)
                if current is None:
                    redis_client.setex(key, window, 1)
                elif int(current) >= max_requests:
                    return jsonify({'error': 'Rate limit exceeded'}), 429
                else:
                    redis_client.incr(key)
            except:
                pass  # Fail open if Redis is down
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def verify_auth():
    token = request.headers.get('Authorization')
    if not token:
        return None
    
    try:
        response = requests.post(f"{USER_SERVICE_URL}/auth/verify", 
                               headers={'Authorization': token}, timeout=5)
        if response.status_code == 200:
            return response.json().get('user')
    except:
        pass
    return None

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'timestamp': time.time()})

@app.route('/auth/login', methods=['POST'])
@rate_limit(max_requests=10, window=300)  # 10 login attempts per 5 minutes
def login():
    try:
        response = requests.post(f"{USER_SERVICE_URL}/auth/login", 
                               json=request.get_json(), timeout=10)
        return jsonify(response.json()), response.status_code
    except requests.RequestException:
        return jsonify({'error': 'Authentication service unavailable'}), 503

@app.route('/predict', methods=['POST'])
@rate_limit(max_requests=30, window=60)  # 30 predictions per minute
def predict():
    user = verify_auth()
    if not user:
        return jsonify({'error': 'Authentication required'}), 401
    
    try:
        # Get ML prediction
        ml_response = requests.post(f"{ML_SERVICE_URL}/predict", 
                                  json=request.get_json(), timeout=30)
        
        if ml_response.status_code != 200:
            return jsonify(ml_response.json()), ml_response.status_code
        
        prediction_data = ml_response.json()
        disease = prediction_data.get('predicted_disease')
        
        # Get recommendations
        rec_response = requests.get(f"{RECOMMENDATION_SERVICE_URL}/recommendations/{disease}", 
                                  timeout=10)
        
        if rec_response.status_code == 200:
            recommendations = rec_response.json()
            prediction_data.update(recommendations)
        
        return jsonify(prediction_data)
    
    except requests.RequestException:
        return jsonify({'error': 'Service unavailable'}), 503

@app.route('/users/<user_id>/profile')
@rate_limit()
def get_user_profile(user_id):
    user = verify_auth()
    if not user:
        return jsonify({'error': 'Authentication required'}), 401
    
    try:
        response = requests.get(f"{USER_SERVICE_URL}/users/{user_id}/profile", 
                              headers=request.headers, timeout=10)
        return jsonify(response.json()), response.status_code
    except requests.RequestException:
        return jsonify({'error': 'User service unavailable'}), 503

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
