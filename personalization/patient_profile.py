from datetime import datetime, timedelta
from typing import Dict, List, Optional
import hashlib
import json
from database.service import DatabaseService

class PatientProfileManager:
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
        self.anonymization_key = "medicare_ai_2024"  # Should be from env
    
    def _anonymize_patient_id(self, patient_id: str) -> str:
        """Create anonymized patient identifier"""
        combined = f"{patient_id}:{self.anonymization_key}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
    
    def create_profile(self, patient_id: str, demographics: Dict, consent: bool = True) -> Dict:
        """Create patient profile with consent"""
        if not consent:
            return {'error': 'Patient consent required'}
        
        anon_id = self._anonymize_patient_id(patient_id)
        
        profile = {
            'anon_id': anon_id,
            'age': demographics.get('age'),
            'gender': demographics.get('gender'),
            'chronic_conditions': demographics.get('chronic_conditions', []),
            'allergies': demographics.get('allergies', []),
            'created_at': datetime.now().isoformat(),
            'prediction_history': [],
            'feedback_history': [],
            'consent_given': consent
        }
        
        # Store in Redis with expiration (HIPAA compliance)
        cache_key = f"patient_profile:{anon_id}"
        self.db_service._set_cache(cache_key, profile, ttl=86400 * 30)  # 30 days
        
        return {'anon_id': anon_id, 'status': 'created'}
    
    def get_profile(self, patient_id: str) -> Optional[Dict]:
        """Get patient profile"""
        anon_id = self._anonymize_patient_id(patient_id)
        cache_key = f"patient_profile:{anon_id}"
        
        profile = self.db_service._get_from_cache(cache_key)
        if profile and profile.get('consent_given'):
            return profile
        return None
    
    def update_prediction_history(self, patient_id: str, prediction_result: Dict, actual_outcome: str = None):
        """Update patient's prediction history"""
        profile = self.get_profile(patient_id)
        if not profile:
            return False
        
        history_entry = {
            'timestamp': datetime.now().isoformat(),
            'predicted_disease': prediction_result.get('prediction'),
            'confidence': prediction_result.get('confidence_score'),
            'symptoms': prediction_result.get('symptoms', []),
            'actual_outcome': actual_outcome,
            'accuracy': 1.0 if actual_outcome == prediction_result.get('prediction') else 0.0 if actual_outcome else None
        }
        
        profile['prediction_history'].append(history_entry)
        
        # Keep only last 20 predictions
        profile['prediction_history'] = profile['prediction_history'][-20:]
        
        # Update accuracy tracking
        if actual_outcome:
            accuracies = [h['accuracy'] for h in profile['prediction_history'] if h['accuracy'] is not None]
            profile['prediction_accuracy'] = accuracies
        
        # Save updated profile
        anon_id = profile['anon_id']
        cache_key = f"patient_profile:{anon_id}"
        self.db_service._set_cache(cache_key, profile, ttl=86400 * 30)
        
        return True
    
    def add_feedback(self, patient_id: str, prediction_id: str, feedback: Dict):
        """Add patient feedback on prediction"""
        profile = self.get_profile(patient_id)
        if not profile:
            return False
        
        feedback_entry = {
            'timestamp': datetime.now().isoformat(),
            'prediction_id': prediction_id,
            'helpful': feedback.get('helpful', False),
            'accurate': feedback.get('accurate', None),
            'comments': feedback.get('comments', ''),
            'recommendation_followed': feedback.get('recommendation_followed', None)
        }
        
        profile['feedback_history'].append(feedback_entry)
        profile['feedback_history'] = profile['feedback_history'][-50:]  # Keep last 50
        
        # Save updated profile
        anon_id = profile['anon_id']
        cache_key = f"patient_profile:{anon_id}"
        self.db_service._set_cache(cache_key, profile, ttl=86400 * 30)
        
        return True
    
    def get_demographic_adjustments(self, patient_id: str) -> Dict:
        """Get demographic-based prediction adjustments"""
        profile = self.get_profile(patient_id)
        if not profile:
            return {}
        
        adjustments = {}
        
        # Age-based adjustments
        age = profile.get('age', 0)
        if age > 65:
            adjustments['elderly_risk_factor'] = 1.2
        elif age < 18:
            adjustments['pediatric_factor'] = 0.8
        
        # Gender-based adjustments for certain conditions
        gender = profile.get('gender', '').lower()
        if gender == 'female':
            adjustments['female_specific_conditions'] = ['Urinary tract infection', 'Migraine']
        elif gender == 'male':
            adjustments['male_specific_conditions'] = ['Heart attack', 'Hypertension']
        
        # Chronic condition adjustments
        chronic_conditions = profile.get('chronic_conditions', [])
        if 'diabetes' in [c.lower() for c in chronic_conditions]:
            adjustments['diabetes_complications'] = ['Fungal infection', 'Urinary tract infection']
        
        return adjustments
    
    def get_personalized_recommendations(self, patient_id: str, base_recommendations: Dict) -> Dict:
        """Personalize recommendations based on patient profile"""
        profile = self.get_profile(patient_id)
        if not profile:
            return base_recommendations
        
        personalized = base_recommendations.copy()
        
        # Filter medications based on allergies
        allergies = profile.get('allergies', [])
        if allergies and 'medications' in personalized:
            filtered_meds = []
            for med in personalized['medications']:
                if not any(allergy.lower() in med.lower() for allergy in allergies):
                    filtered_meds.append(med)
            personalized['medications'] = filtered_meds
            
            if len(filtered_meds) < len(personalized['medications']):
                personalized['allergy_warning'] = f"Some medications filtered due to allergies: {', '.join(allergies)}"
        
        # Adjust recommendations based on chronic conditions
        chronic_conditions = profile.get('chronic_conditions', [])
        if chronic_conditions:
            personalized['chronic_condition_note'] = f"Consider existing conditions: {', '.join(chronic_conditions)}"
        
        # Add historical context
        history = profile.get('prediction_history', [])
        if history:
            recent_predictions = [h['predicted_disease'] for h in history[-3:]]
            if len(set(recent_predictions)) == 1:  # Same prediction repeatedly
                personalized['pattern_note'] = f"Recent pattern detected: {recent_predictions[0]}"
        
        return personalized
