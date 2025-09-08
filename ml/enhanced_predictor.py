import numpy as np
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
import pickle
from typing import Dict, List, Tuple
from datetime import datetime

class EnhancedPredictor:
    def __init__(self):
        self.models = {}
        self.ensemble = None
        self.confidence_threshold = 0.7
        self.uncertainty_threshold = 0.3
        
    def load_models(self, model_paths: Dict[str, str]):
        """Load multiple models for ensemble"""
        for name, path in model_paths.items():
            try:
                with open(path, 'rb') as f:
                    self.models[name] = pickle.load(f)
            except Exception as e:
                print(f"Failed to load {name}: {e}")
    
    def create_ensemble(self):
        """Create ensemble from loaded models"""
        if len(self.models) >= 2:
            estimators = [(name, model) for name, model in self.models.items()]
            self.ensemble = VotingClassifier(estimators=estimators, voting='soft')
    
    def predict_with_confidence(self, X: np.ndarray, patient_profile: Dict = None) -> Dict:
        """Enhanced prediction with confidence and uncertainty"""
        results = {}
        
        # Individual model predictions
        model_predictions = {}
        model_probabilities = {}
        
        for name, model in self.models.items():
            try:
                pred = model.predict(X)[0]
                proba = model.predict_proba(X)[0]
                
                model_predictions[name] = pred
                model_probabilities[name] = proba
                
            except Exception as e:
                print(f"Prediction failed for {name}: {e}")
        
        # Ensemble prediction if available
        if self.ensemble and len(model_predictions) >= 2:
            ensemble_pred = self.ensemble.predict(X)[0]
            ensemble_proba = self.ensemble.predict_proba(X)[0]
            
            model_predictions['ensemble'] = ensemble_pred
            model_probabilities['ensemble'] = ensemble_proba
        
        # Calculate confidence metrics
        confidence_metrics = self._calculate_confidence_metrics(model_probabilities)
        
        # Apply personalization adjustments
        if patient_profile:
            confidence_metrics = self._apply_personalization(confidence_metrics, patient_profile)
        
        # Determine final prediction
        final_prediction = self._get_consensus_prediction(model_predictions, confidence_metrics)
        
        return {
            'prediction': final_prediction['disease'],
            'confidence_score': final_prediction['confidence'],
            'uncertainty_score': final_prediction['uncertainty'],
            'requires_review': final_prediction['requires_review'],
            'model_agreement': confidence_metrics['agreement_score'],
            'individual_predictions': model_predictions,
            'recommendation_strength': self._get_recommendation_strength(final_prediction),
            'timestamp': datetime.now().isoformat()
        }
    
    def _calculate_confidence_metrics(self, model_probabilities: Dict) -> Dict:
        """Calculate confidence and uncertainty metrics"""
        if not model_probabilities:
            return {'confidence': 0.0, 'uncertainty': 1.0, 'agreement_score': 0.0}
        
        # Get max probabilities for each model
        max_probas = [np.max(proba) for proba in model_probabilities.values()]
        
        # Calculate agreement between models
        predictions = [np.argmax(proba) for proba in model_probabilities.values()]
        agreement_score = len(set(predictions)) / len(predictions) if predictions else 0
        
        # Average confidence
        avg_confidence = np.mean(max_probas)
        
        # Uncertainty as variance in predictions
        uncertainty = np.var(max_probas) if len(max_probas) > 1 else 0.0
        
        return {
            'confidence': avg_confidence,
            'uncertainty': uncertainty,
            'agreement_score': 1.0 - agreement_score  # Higher is better
        }
    
    def _apply_personalization(self, metrics: Dict, patient_profile: Dict) -> Dict:
        """Apply demographic and history-based adjustments"""
        adjusted_metrics = metrics.copy()
        
        # Age-based confidence adjustment
        age = patient_profile.get('age', 0)
        if age > 65:
            adjusted_metrics['confidence'] *= 0.95  # Slightly lower confidence for elderly
        elif age < 18:
            adjusted_metrics['confidence'] *= 0.90  # Lower confidence for children
        
        # History-based adjustment
        prediction_history = patient_profile.get('prediction_accuracy', [])
        if prediction_history:
            historical_accuracy = np.mean(prediction_history[-5:])  # Last 5 predictions
            adjustment_factor = 0.8 + (historical_accuracy * 0.4)  # 0.8 to 1.2 range
            adjusted_metrics['confidence'] *= adjustment_factor
        
        # Chronic condition adjustment
        chronic_conditions = patient_profile.get('chronic_conditions', [])
        if chronic_conditions:
            adjusted_metrics['uncertainty'] += len(chronic_conditions) * 0.05
        
        return adjusted_metrics
    
    def _get_consensus_prediction(self, predictions: Dict, metrics: Dict) -> Dict:
        """Get consensus prediction with confidence assessment"""
        if not predictions:
            return {
                'disease': 'Unknown',
                'confidence': 0.0,
                'uncertainty': 1.0,
                'requires_review': True
            }
        
        # Use ensemble if available, otherwise majority vote
        if 'ensemble' in predictions:
            final_pred = predictions['ensemble']
        else:
            # Majority vote
            pred_counts = {}
            for pred in predictions.values():
                pred_counts[pred] = pred_counts.get(pred, 0) + 1
            final_pred = max(pred_counts, key=pred_counts.get)
        
        confidence = metrics['confidence']
        uncertainty = metrics['uncertainty']
        
        # Determine if human review is required
        requires_review = (
            confidence < self.confidence_threshold or
            uncertainty > self.uncertainty_threshold or
            metrics['agreement_score'] < 0.6
        )
        
        return {
            'disease': final_pred,
            'confidence': confidence,
            'uncertainty': uncertainty,
            'requires_review': requires_review
        }
    
    def _get_recommendation_strength(self, prediction: Dict) -> str:
        """Get recommendation strength based on confidence"""
        confidence = prediction['confidence']
        
        if confidence >= 0.9:
            return 'high'
        elif confidence >= 0.7:
            return 'medium'
        elif confidence >= 0.5:
            return 'low'
        else:
            return 'very_low'
