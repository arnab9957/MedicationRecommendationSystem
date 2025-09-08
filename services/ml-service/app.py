from flask import Flask, request, jsonify
import numpy as np
import pickle
import os
from typing import List, Dict

app = Flask(__name__)

# Load model
try:
    model_path = os.getenv('MODEL_PATH', '/app/models/svc.pkl')
    svc = pickle.load(open(model_path, 'rb'))
except Exception as e:
    svc = None
    print(f"Model loading error: {e}")

symptoms_dict = {
    'itching': 0, 'skin_rash': 1, 'continuous_sneezing': 3, 'joint_pain': 6,
    'stomach_pain': 7, 'fatigue': 14, 'headache': 31, 'cough': 24,
    'high_fever': 25, 'nausea': 34, 'vomiting': 11, 'dizziness': 64,
    'chest_pain': 56, 'back_pain': 37
}

diseases_list = {
    15: 'Fungal infection', 4: 'Allergy', 16: 'GERD', 12: 'Diabetes',
    23: 'Hypertension', 30: 'Migraine', 10: 'Common Cold'
}

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'model_loaded': svc is not None})

@app.route('/predict', methods=['POST'])
def predict():
    if not svc:
        return jsonify({'error': 'Model not available'}), 503
    
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    
    if not symptoms:
        return jsonify({'error': 'No symptoms provided'}), 400
    
    try:
        input_vector = np.zeros(len(symptoms_dict))
        for symptom in symptoms:
            if symptom in symptoms_dict:
                input_vector[symptoms_dict[symptom]] = 1
        
        prediction = svc.predict([input_vector])[0]
        disease = diseases_list.get(prediction, "Unknown Disease")
        
        return jsonify({
            'predicted_disease': disease,
            'confidence': float(max(svc.predict_proba([input_vector])[0]))
        })
    
    except Exception as e:
        return jsonify({'error': 'Prediction failed'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
