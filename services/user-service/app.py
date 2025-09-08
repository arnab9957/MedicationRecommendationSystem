from flask import Flask, request, jsonify
import jwt
import os
from datetime import datetime, timedelta
from enum import Enum

app = Flask(__name__)

class UserRole(Enum):
    PATIENT = "patient"
    PROVIDER = "provider"
    ADMIN = "admin"

JWT_SECRET = os.getenv('JWT_SECRET', 'default-secret')

# Mock user database
users_db = {
    'patient@example.com': {'role': UserRole.PATIENT, 'mfa_enabled': True},
    'doctor@hospital.com': {'role': UserRole.PROVIDER, 'mfa_enabled': True},
    'admin@admin.com': {'role': UserRole.ADMIN, 'mfa_enabled': True}
}

@app.route('/health')
def health():
    return jsonify({'status': 'healthy'})

@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    
    if not email or email not in users_db:
        return jsonify({'error': 'Invalid credentials'}), 401
    
    user = users_db[email]
    token = jwt.encode({
        'user_id': email,
        'role': user['role'].value,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }, JWT_SECRET, algorithm='HS256')
    
    return jsonify({
        'token': token,
        'role': user['role'].value,
        'mfa_required': user['mfa_enabled']
    })

@app.route('/auth/verify', methods=['POST'])
def verify_token():
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        return jsonify({'valid': True, 'user': payload})
    except jwt.ExpiredSignatureError:
        return jsonify({'valid': False, 'error': 'Token expired'}), 401
    except jwt.InvalidTokenError:
        return jsonify({'valid': False, 'error': 'Invalid token'}), 401

@app.route('/users/<user_id>/profile')
def get_profile(user_id):
    if user_id in users_db:
        user = users_db[user_id]
        return jsonify({
            'user_id': user_id,
            'role': user['role'].value,
            'mfa_enabled': user['mfa_enabled']
        })
    return jsonify({'error': 'User not found'}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)
