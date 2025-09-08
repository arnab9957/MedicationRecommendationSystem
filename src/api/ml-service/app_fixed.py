from flask import Flask, request, jsonify
import numpy as np
import sys
import os
sys.path.append('/app')
sys.path.append('.')
from utils.model_loader import load_model, ensure_model_exists

app = Flask(__name__)

# Ensure model exists and load it
ensure_model_exists()
svc = load_model()

# Disease mapping
diseases_list = {
    0: 'Common Cold', 1: 'Migraine', 2: 'Fever', 3: 'Gastroenteritis', 4: 'Hypertension'
}

# Simple symptom mapping
symptom_mapping = {
    'headache': 0, 'fever': 1, 'cough': 2, 'nausea': 3, 'fatigue': 4,
    'dizziness': 5, 'chest_pain': 6, 'back_pain': 7, 'stomach_pain': 8, 'joint_pain': 9
}

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'model_loaded': svc is not None,
        'model_path': 'models/svc.pkl'
    })

@app.route('/predict', methods=['POST'])
def predict():
    if not svc:
        return jsonify({'error': 'Model not available'}), 503
    
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    
    if not symptoms:
        return jsonify({'error': 'No symptoms provided'}), 400
    
    try:
        # Create input vector
        input_vector = np.zeros(len(symptom_mapping))
        valid_symptoms = []
        
        for symptom in symptoms:
            symptom_clean = symptom.lower().strip().replace(' ', '_')
            if symptom_clean in symptom_mapping:
                input_vector[symptom_mapping[symptom_clean]] = 1
                valid_symptoms.append(symptom)
        
        if not valid_symptoms:
            return jsonify({'error': 'No valid symptoms found'}), 400
        
        # Make prediction
        prediction = svc.predict([input_vector])[0]
        confidence = float(max(svc.predict_proba([input_vector])[0]))
        disease = diseases_list.get(prediction, "Unknown Disease")
        
        return jsonify({
            'predicted_disease': disease,
            'confidence': confidence,
            'valid_symptoms': valid_symptoms,
            'model_version': '1.0'
        })
    
    except Exception as e:
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500

@app.route('/symptoms')
def get_symptoms():
    """Get available symptoms"""
    return jsonify({
        'symptoms': list(symptom_mapping.keys()),
        'total_symptoms': len(symptom_mapping)
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
