from flask import Flask, request, jsonify
import numpy as np
import pickle
import os
import sys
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

# Disease mapping (keep for backward compatibility)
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

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'model_loaded': svc is not None,
        'database_connected': db_service.redis_client is not None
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
                input_vector[symptom_mapping[symptom] - 1] = 1  # Adjust for 0-based indexing
                valid_symptoms.append(symptom)
        
        if not valid_symptoms:
            return jsonify({'error': 'No valid symptoms found'}), 400
        
        # Make prediction
        prediction = svc.predict([input_vector])[0]
        confidence = float(max(svc.predict_proba([input_vector])[0]))
        disease = diseases_list.get(prediction, "Unknown Disease")
        
        # Log prediction to database
        db_service.log_prediction(user_id, valid_symptoms, disease, confidence)
        
        return jsonify({
            'predicted_disease': disease,
            'confidence': confidence,
            'valid_symptoms': valid_symptoms
        })
    
    except Exception as e:
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500

@app.route('/history/<user_id>')
def get_history(user_id):
    try:
        limit = request.args.get('limit', 10, type=int)
        history = db_service.get_user_prediction_history(user_id, limit)
        return jsonify({'history': history})
    except Exception as e:
        return jsonify({'error': f'Failed to get history: {str(e)}'}), 500

@app.route('/cache/clear', methods=['POST'])
def clear_cache():
    try:
        pattern = request.json.get('pattern') if request.json else None
        db_service.invalidate_cache(pattern)
        return jsonify({'message': 'Cache cleared'})
    except Exception as e:
        return jsonify({'error': f'Failed to clear cache: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
