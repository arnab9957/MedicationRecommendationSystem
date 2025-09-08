from flask import Flask, request, jsonify
import numpy as np
import pickle
import os
import pandas as pd
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split

app = Flask(__name__)

# Global variables for model
svc = None
label_encoder = None
feature_names = []

def load_or_create_model():
    """Load existing model or create new one"""
    global svc, label_encoder, feature_names
    
    # Adjust paths for new structure
    models_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'models')
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    
    try:
        # Try to load existing model
        svc_path = os.path.join(models_dir, 'svc.pkl')
        encoder_path = os.path.join(models_dir, 'label_encoder.pkl')
        features_path = os.path.join(models_dir, 'feature_names.pkl')
        
        if os.path.exists(svc_path):
            with open(svc_path, 'rb') as f:
                svc = pickle.load(f)
            with open(encoder_path, 'rb') as f:
                label_encoder = pickle.load(f)
            with open(features_path, 'rb') as f:
                feature_names = pickle.load(f)
            print("Model loaded successfully")
            return True
    except Exception as e:
        print(f"Failed to load model: {e}")
    
    # Create new model if loading failed
    try:
        training_data_path = os.path.join(data_dir, 'Training.csv')
        if os.path.exists(training_data_path):
            print("Training new model...")
            df = pd.read_csv(training_data_path)
            
            X = df.drop('prognosis', axis=1)
            y = df['prognosis']
            
            # Create label encoder
            label_encoder = LabelEncoder()
            y_encoded = label_encoder.fit_transform(y)
            
            # Train model
            svc = SVC(kernel='linear', probability=True, random_state=42)
            svc.fit(X, y_encoded)
            
            # Store feature names
            feature_names = list(X.columns)
            
            # Save model
            os.makedirs(models_dir, exist_ok=True)
            with open(svc_path, 'wb') as f:
                pickle.dump(svc, f)
            with open(encoder_path, 'wb') as f:
                pickle.dump(label_encoder, f)
            with open(features_path, 'wb') as f:
                pickle.dump(feature_names, f)
            
            print("Model trained and saved successfully")
            return True
    except Exception as e:
        print(f"Failed to create model: {e}")
    
    return False

# Initialize model on startup
load_or_create_model()

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'model_loaded': svc is not None,
        'features_count': len(feature_names)
    })

@app.route('/predict', methods=['POST'])
def predict():
    global svc, label_encoder, feature_names
    
    # Ensure model is loaded
    if svc is None:
        if not load_or_create_model():
            return jsonify({'error': 'Model not available and cannot be created'}), 503
    
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    
    if not symptoms:
        return jsonify({'error': 'No symptoms provided'}), 400
    
    try:
        # Create input vector
        input_vector = np.zeros(len(feature_names))
        valid_symptoms = []
        
        for symptom in symptoms:
            symptom_clean = symptom.lower().strip().replace(' ', '_')
            
            # Find matching feature
            for i, feature in enumerate(feature_names):
                if symptom_clean == feature or symptom_clean in feature:
                    input_vector[i] = 1
                    valid_symptoms.append(symptom)
                    break
        
        if not valid_symptoms:
            return jsonify({
                'error': 'No valid symptoms found',
                'available_symptoms': feature_names[:10]
            }), 400
        
        # Make prediction
        prediction_encoded = svc.predict([input_vector])[0]
        confidence = float(max(svc.predict_proba([input_vector])[0]))
        disease = label_encoder.inverse_transform([prediction_encoded])[0]
        
        return jsonify({
            'predicted_disease': disease,
            'confidence': confidence,
            'valid_symptoms': valid_symptoms
        })
    
    except Exception as e:
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500

@app.route('/symptoms')
def get_symptoms():
    return jsonify({
        'symptoms': feature_names[:20],  # First 20 symptoms
        'total_symptoms': len(feature_names)
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
