from flask import Flask, request, jsonify
import numpy as np
import pickle
import os

app = Flask(__name__)

# Load model and feature names
try:
    with open('models/svc.pkl', 'rb') as f:
        svc = pickle.load(f)
    
    with open('models/label_encoder.pkl', 'rb') as f:
        label_encoder = pickle.load(f)
    
    with open('models/feature_names.pkl', 'rb') as f:
        feature_names = pickle.load(f)
    
    print(f"Model loaded with {len(feature_names)} features")
    
except Exception as e:
    svc = None
    label_encoder = None
    feature_names = []
    print(f"Model loading error: {e}")

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'model_loaded': svc is not None,
        'features_count': len(feature_names),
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
        # Create input vector with correct number of features
        input_vector = np.zeros(len(feature_names))
        valid_symptoms = []
        
        # Map symptoms to feature indices
        for symptom in symptoms:
            symptom_clean = symptom.lower().strip().replace(' ', '_')
            
            # Try exact match first
            if symptom_clean in feature_names:
                idx = feature_names.index(symptom_clean)
                input_vector[idx] = 1
                valid_symptoms.append(symptom)
            else:
                # Try partial matches
                for i, feature in enumerate(feature_names):
                    if symptom_clean in feature or feature in symptom_clean:
                        input_vector[i] = 1
                        valid_symptoms.append(symptom)
                        break
        
        if not valid_symptoms:
            return jsonify({
                'error': 'No valid symptoms found',
                'available_symptoms': feature_names[:20]  # Show first 20 as examples
            }), 400
        
        # Make prediction
        prediction_encoded = svc.predict([input_vector])[0]
        confidence = float(max(svc.predict_proba([input_vector])[0]))
        
        # Decode prediction
        disease = label_encoder.inverse_transform([prediction_encoded])[0]
        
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
        'symptoms': feature_names,
        'total_symptoms': len(feature_names)
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
