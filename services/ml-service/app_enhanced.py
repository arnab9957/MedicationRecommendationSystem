from flask import Flask, request, jsonify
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

app = Flask(__name__)
db_service = DatabaseService()
predictor = EnhancedPredictor()
profile_manager = PatientProfileManager(db_service)
feedback_system = FeedbackSystem(db_service)

# Load models for ensemble
model_paths = {
    'svm': '/app/models/svc.pkl',
    # Add more models as available
}
predictor.load_models(model_paths)
predictor.create_ensemble()

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'models_loaded': len(predictor.models),
        'ensemble_available': predictor.ensemble is not None,
        'database_connected': db_service.redis_client is not None
    })

@app.route('/predict/enhanced', methods=['POST'])
def enhanced_predict():
    """Enhanced prediction with confidence, uncertainty, and personalization"""
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    patient_id = data.get('patient_id')
    demographics = data.get('demographics', {})
    
    if not symptoms:
        return jsonify({'error': 'No symptoms provided'}), 400
    
    try:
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
        
        # Add symptoms to result
        prediction_result['symptoms'] = valid_symptoms
        prediction_result['prediction_id'] = prediction_id
        
        # Update patient history
        if patient_id and patient_profile:
            profile_manager.update_prediction_history(patient_id, prediction_result)
        
        # Log prediction
        db_service.log_prediction(
            patient_id or 'anonymous', 
            valid_symptoms, 
            prediction_result['prediction'], 
            prediction_result['confidence_score']
        )
        
        return jsonify(prediction_result)
    
    except Exception as e:
        return jsonify({'error': f'Enhanced prediction failed: {str(e)}'}), 500

@app.route('/recommendations/personalized', methods=['POST'])
def personalized_recommendations():
    """Get personalized recommendations based on patient profile"""
    data = request.get_json()
    disease = data.get('disease')
    patient_id = data.get('patient_id')
    
    if not disease:
        return jsonify({'error': 'Disease required'}), 400
    
    try:
        # Get base recommendations
        base_recommendations = db_service.get_recommendations(disease)
        
        # Personalize if patient profile available
        if patient_id:
            personalized = profile_manager.get_personalized_recommendations(
                patient_id, base_recommendations
            )
            return jsonify(personalized)
        
        return jsonify(base_recommendations)
    
    except Exception as e:
        return jsonify({'error': f'Failed to get recommendations: {str(e)}'}), 500

@app.route('/feedback/outcome', methods=['POST'])
def submit_outcome_feedback():
    """Submit actual outcome feedback"""
    data = request.get_json()
    prediction_id = data.get('prediction_id')
    patient_id = data.get('patient_id')
    outcome_data = data.get('outcome_data', {})
    
    if not prediction_id:
        return jsonify({'error': 'Prediction ID required'}), 400
    
    try:
        success = feedback_system.collect_outcome_feedback(prediction_id, patient_id, outcome_data)
        
        # Update patient profile with accuracy
        if patient_id and outcome_data.get('actual_diagnosis'):
            profile_manager.update_prediction_history(
                patient_id, 
                {'prediction': outcome_data.get('predicted_diagnosis', '')},
                outcome_data['actual_diagnosis']
            )
        
        return jsonify({'success': success})
    
    except Exception as e:
        return jsonify({'error': f'Failed to submit feedback: {str(e)}'}), 500

@app.route('/feedback/user', methods=['POST'])
def submit_user_feedback():
    """Submit user satisfaction feedback"""
    data = request.get_json()
    prediction_id = data.get('prediction_id')
    user_feedback = data.get('feedback', {})
    
    if not prediction_id:
        return jsonify({'error': 'Prediction ID required'}), 400
    
    try:
        success = feedback_system.collect_user_feedback(prediction_id, user_feedback)
        return jsonify({'success': success})
    
    except Exception as e:
        return jsonify({'error': f'Failed to submit user feedback: {str(e)}'}), 500

@app.route('/analytics/accuracy')
def get_accuracy_analytics():
    """Get prediction accuracy analytics"""
    days = request.args.get('days', 30, type=int)
    
    try:
        accuracy_analysis = feedback_system.analyze_prediction_accuracy(days)
        return jsonify(accuracy_analysis)
    
    except Exception as e:
        return jsonify({'error': f'Failed to get accuracy analytics: {str(e)}'}), 500

@app.route('/analytics/satisfaction')
def get_satisfaction_analytics():
    """Get user satisfaction analytics"""
    days = request.args.get('days', 30, type=int)
    
    try:
        satisfaction_metrics = feedback_system.get_user_satisfaction_metrics(days)
        return jsonify(satisfaction_metrics)
    
    except Exception as e:
        return jsonify({'error': f'Failed to get satisfaction analytics: {str(e)}'}), 500

@app.route('/profile/create', methods=['POST'])
def create_patient_profile():
    """Create patient profile with consent"""
    data = request.get_json()
    patient_id = data.get('patient_id')
    demographics = data.get('demographics', {})
    consent = data.get('consent', False)
    
    if not patient_id or not consent:
        return jsonify({'error': 'Patient ID and consent required'}), 400
    
    try:
        result = profile_manager.create_profile(patient_id, demographics, consent)
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': f'Failed to create profile: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
