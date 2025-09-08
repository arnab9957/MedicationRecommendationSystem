import pytest
import numpy as np
from unittest.mock import Mock, patch
from ml.enhanced_predictor import EnhancedPredictor

class TestEnhancedPredictor:
    def setup_method(self):
        self.predictor = EnhancedPredictor()
        
    def test_load_models(self):
        mock_model = Mock()
        with patch('pickle.load', return_value=mock_model):
            with patch('builtins.open', Mock()):
                self.predictor.load_models({'test_model': 'path/to/model.pkl'})
                assert 'test_model' in self.predictor.models
    
    def test_predict_with_confidence_no_models(self):
        X = np.array([[1, 0, 1, 0]])
        result = self.predictor.predict_with_confidence(X)
        assert result['prediction'] == 'Unknown'
        assert result['confidence_score'] == 0.0
    
    def test_confidence_calculation(self):
        model_probabilities = {
            'model1': np.array([0.8, 0.1, 0.1]),
            'model2': np.array([0.7, 0.2, 0.1])
        }
        metrics = self.predictor._calculate_confidence_metrics(model_probabilities)
        assert 0 <= metrics['confidence'] <= 1
        assert 0 <= metrics['uncertainty'] <= 1
        assert 0 <= metrics['agreement_score'] <= 1
    
    def test_personalization_adjustment(self):
        metrics = {'confidence': 0.8, 'uncertainty': 0.2, 'agreement_score': 0.9}
        patient_profile = {'age': 70, 'chronic_conditions': ['diabetes']}
        
        adjusted = self.predictor._apply_personalization(metrics, patient_profile)
        assert adjusted['confidence'] < metrics['confidence']  # Elderly adjustment
        assert adjusted['uncertainty'] > metrics['uncertainty']  # Chronic condition adjustment
