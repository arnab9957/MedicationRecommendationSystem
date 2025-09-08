from flask import Flask, request, jsonify, g
import numpy as np
import sys
import os
import uuid
from datetime import datetime
sys.path.append('/app')
from database.service import DatabaseService
from ml.enhanced_predictor import EnhancedPredictor
from personalization.patient_profile import PatientProfileManager
from feedback.feedback_system import FeedbackSystem
from monitoring.metrics import MetricsCollector, track_prediction
from monitoring.logging_config import HIPAALogger

app = Flask(__name__)

# Initialize monitoring
metrics = MetricsCollector(app)
hipaa_logger = HIPAALogger(app)

# Initialize services
db_service = DatabaseService()
predictor = EnhancedPredictor()
profile_manager = PatientProfileManager(db_service)
feedback_system = FeedbackSystem(db_service)

# Load models
model_paths = {'svm': '/app/models/svc.pkl'}
predictor.load_models(model_paths)
predictor.create_ensemble()

@app.before_request
def before_request():
    g.request_id = str(uuid.uuid4())
    g.start_time = datetime.now()

@app.after_request
def after_request(response):
    # Log request completion
    duration = (datetime.now() - g.start_time).total_seconds()
    
    app.logger.info('Request completed', extra={
        'extra_fields': {
            'request_id': g.request_id,
            'method': request.method,
            'path': request.path,
            'status_code': response.status_code,
            'duration_seconds': duration
        }
    })
    
    return response

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'models_loaded': len(predictor.models),
        'ensemble_available': predictor.ensemble is not None,
        'database_connected': db_service.redis_client is not None,
        'request_id': g.request_id
    })

@app.route('/predict/enhanced', methods=['POST'])
@track_prediction('enhanced')
def enhanced_predict():
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    patient_id = data.get('patient_id')
    demographics = data.get('demographics', {})
    
    if not symptoms:
        app.logger.warning('Prediction request without symptoms', extra={
            'extra_fields': {'request_id': g.request_id, 'patient_id': patient_id}
        })
        return jsonify({'error': 'No symptoms provided'}), 400
    
    try:
        # Log PHI access
        if patient_id:
            hipaa_logger.log_phi_access(patient_id, 'symptoms', 'prediction_request')
        
        # Get symptom mapping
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
        
        # Get or create patient profile
        patient_profile = None
        if patient_id:
            patient_profile = profile_manager.get_profile(patient_id)
            if not patient_profile and demographics:
                consent = data.get('consent', False)
                profile_result = profile_manager.create_profile(patient_id, demographics, consent)
                if 'anon_id' in profile_result:
                    patient_profile = profile_manager.get_profile(patient_id)
        
        # Enhanced prediction
        prediction_result = predictor.predict_with_confidence(
            input_vector.reshape(1, -1), 
            patient_profile
        )
        
        # Generate unique prediction ID
        prediction_id = str(uuid.uuid4())
        prediction_result['prediction_id'] = prediction_id
        prediction_result['symptoms'] = valid_symptoms
        prediction_result['request_id'] = g.request_id
        
        # Log prediction
        hipaa_logger.log_prediction(
            patient_id or 'anonymous',
            valid_symptoms,
            prediction_result['prediction'],
            prediction_result['confidence_score']
        )
        
        # Update patient history
        if patient_id and patient_profile:
            profile_manager.update_prediction_history(patient_id, prediction_result)
        
        # Store in database
        db_service.log_prediction(
            patient_id or 'anonymous', 
            valid_symptoms, 
            prediction_result['prediction'], 
            prediction_result['confidence_score']
        )
        
        app.logger.info('Prediction completed', extra={
            'extra_fields': {
                'request_id': g.request_id,
                'patient_id': patient_id,
                'prediction': prediction_result['prediction'],
                'confidence': prediction_result['confidence_score'],
                'requires_review': prediction_result['requires_review']
            }
        })
        
        return jsonify(prediction_result)
    
    except Exception as e:
        app.logger.error('Prediction failed', extra={
            'extra_fields': {
                'request_id': g.request_id,
                'patient_id': patient_id,
                'error': str(e)
            }
        })
        return jsonify({'error': f'Enhanced prediction failed: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
