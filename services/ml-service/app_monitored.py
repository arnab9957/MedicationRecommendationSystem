from flask import Flask, request, jsonify
import numpy as np
import pickle
import os
import sys
import requests
import json
from datetime import datetime
sys.path.append('/app')
from database.service import DatabaseService

app = Flask(__name__)
db_service = DatabaseService()

# Load model
try:
    model_path = os.getenv('MODEL_PATH', '/app/models/svc.pkl')
    svc = pickle.load(open(model_path, 'rb'))
except Exception as e:
    svc = None
    print(f"Model loading error: {e}")

# Monitoring service URL
MONITORING_SERVICE_URL = os.getenv('MONITORING_SERVICE_URL', 'http://monitoring-service:5004')

# Disease mapping
diseases_list = {
    15: 'Fungal infection', 4: 'Allergy', 16: 'GERD', 9: 'Chronic cholestasis',
    14: 'Drug Reaction', 33: 'Peptic ulcer diseae', 1: 'AIDS', 12: 'Diabetes',
    17: 'Gastroenteritis', 6: 'Bronchial Asthma', 23: 'Hypertension',
    30: 'Migraine', 7: 'Cervical spondylosis', 32: 'Paralysis (brain hemorrhage)',
    28: 'Jaundice', 29: 'Malaria', 8: 'Chicken pox', 11: 'Dengue',
    37: 'Typhoid', 40: 'hepatitis A', 19: 'Hepatitis B', 20: 'Hepatitis C',
    21: 'Hepatitis D', 22: 'Hepatitis E', 3: 'Alcoholic hepatitis',
    36: 'Tuberculosis', 10: 'Common Cold', 34: 'Pneumonia',
    13: 'Dimorphic hemmorhoids(piles)', 18: 'Heart attack', 39: 'Varicose veins',
    26: 'Hypothyroidism', 24: 'Hyperthyroidism', 25: 'Hypoglycemia',
    31: 'Osteoarthristis', 5: 'Arthritis', 0: '(vertigo) Paroymsal  Positional Vertigo',
    2: 'Acne', 38: 'Urinary tract infection', 35: 'Psoriasis', 27: 'Impetigo'
}

def log_prediction_performance(input_vector, prediction, confidence):
    """Log prediction data for monitoring"""
    try:
        # Store prediction data for drift detection
        prediction_data = {
            'input_vector': input_vector.tolist(),
            'prediction': int(prediction),
            'confidence': float(confidence),
            'timestamp': datetime.now().isoformat()
        }
        
        # Store in Redis for batch processing
        if db_service.redis_client:
            key = f"predictions:{datetime.now().strftime('%Y-%m-%d')}"
            db_service.redis_client.lpush(key, json.dumps(prediction_data))
            db_service.redis_client.expire(key, 86400 * 7)  # 7 days
    except Exception as e:
        print(f"Failed to log prediction: {e}")

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'model_loaded': svc is not None,
        'database_connected': db_service.redis_client is not None,
        'monitoring_enabled': True
    })

@app.route('/predict', methods=['POST'])
def predict():
    if not svc:
        return jsonify({'error': 'Model not available'}), 503
    
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    user_id = data.get('user_id', 'anonymous')
    
    if not symptoms:
        return jsonify({'error': 'No symptoms provided'}), 400
    
    try:
        # Get symptom mapping from database with caching
        symptom_mapping = db_service.get_symptom_mapping()
        
        # Create input vector
        input_vector = np.zeros(len(symptom_mapping))
        valid_symptoms = []
        
        for symptom in symptoms:
            if symptom in symptom_mapping:
                input_vector[symptom_mapping[symptom] - 1] = 1
                valid_symptoms.append(symptom)
        
        if not valid_symptoms:
            return jsonify({'error': 'No valid symptoms found'}), 400
        
        # Make prediction
        prediction = svc.predict([input_vector])[0]
        confidence = float(max(svc.predict_proba([input_vector])[0]))
        disease = diseases_list.get(prediction, "Unknown Disease")
        
        # Log prediction for monitoring
        log_prediction_performance(input_vector, prediction, confidence)
        
        # Log prediction to database
        db_service.log_prediction(user_id, valid_symptoms, disease, confidence)
        
        return jsonify({
            'predicted_disease': disease,
            'confidence': confidence,
            'valid_symptoms': valid_symptoms,
            'model_version': '1.0'
        })
    
    except Exception as e:
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500

@app.route('/model/performance', methods=['POST'])
def report_performance():
    """Report actual outcomes for performance monitoring"""
    try:
        data = request.get_json()
        predictions = data.get('predictions', [])
        actuals = data.get('actuals', [])
        
        # Forward to monitoring service
        response = requests.post(
            f"{MONITORING_SERVICE_URL}/performance/log",
            json={'predictions': predictions, 'actuals': actuals},
            timeout=10
        )
        
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/drift/check')
def check_drift():
    """Check for data drift in recent predictions"""
    try:
        if not db_service.redis_client:
            return jsonify({'error': 'Redis not available'}), 503
        
        # Get recent predictions
        today_key = f"predictions:{datetime.now().strftime('%Y-%m-%d')}"
        yesterday_key = f"predictions:{(datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')}"
        
        today_data = db_service.redis_client.lrange(today_key, 0, 100)
        yesterday_data = db_service.redis_client.lrange(yesterday_key, 0, 100)
        
        if not today_data or not yesterday_data:
            return jsonify({'message': 'Insufficient data for drift detection'})
        
        # Extract input vectors
        today_vectors = [json.loads(d)['input_vector'] for d in today_data]
        yesterday_vectors = [json.loads(d)['input_vector'] for d in yesterday_data]
        
        # Forward to monitoring service
        response = requests.post(
            f"{MONITORING_SERVICE_URL}/drift/check",
            json={
                'reference_data': yesterday_vectors,
                'current_data': today_vectors
            },
            timeout=30
        )
        
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
