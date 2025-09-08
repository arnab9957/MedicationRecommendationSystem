import pytest
import requests
import json
from datetime import datetime

class TestAPIIntegration:
    @pytest.fixture
    def base_url(self):
        return "http://localhost:5001"
    
    def test_health_endpoint(self, base_url):
        response = requests.get(f"{base_url}/health")
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
    
    def test_enhanced_prediction(self, base_url):
        payload = {
            "symptoms": ["headache", "fever", "nausea"],
            "patient_id": "test_patient_123",
            "demographics": {"age": 35, "gender": "female"},
            "consent": True
        }
        response = requests.post(f"{base_url}/predict/enhanced", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert 'prediction' in data
        assert 'confidence_score' in data
        assert 'uncertainty_score' in data
        assert 'requires_review' in data
        assert isinstance(data['confidence_score'], float)
        assert 0 <= data['confidence_score'] <= 1
    
    def test_personalized_recommendations(self, base_url):
        payload = {
            "disease": "Migraine",
            "patient_id": "test_patient_123"
        }
        response = requests.post(f"{base_url}/recommendations/personalized", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert 'disease' in data
        assert 'medications' in data
        assert 'precautions' in data
    
    def test_feedback_submission(self, base_url):
        # Submit outcome feedback
        payload = {
            "prediction_id": "test_prediction_123",
            "patient_id": "test_patient_123",
            "outcome_data": {
                "actual_diagnosis": "Migraine",
                "treatment_effectiveness": 4,
                "recommendation_followed": True
            }
        }
        response = requests.post(f"{base_url}/feedback/outcome", json=payload)
        assert response.status_code == 200
        assert response.json()['success'] == True
    
    def test_analytics_endpoints(self, base_url):
        # Test accuracy analytics
        response = requests.get(f"{base_url}/analytics/accuracy?days=7")
        assert response.status_code == 200
        
        # Test satisfaction analytics
        response = requests.get(f"{base_url}/analytics/satisfaction?days=7")
        assert response.status_code == 200
