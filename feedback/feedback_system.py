from datetime import datetime, timedelta
from typing import Dict, List
import numpy as np
from database.service import DatabaseService
import json

class FeedbackSystem:
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
        self.feedback_threshold = 10  # Minimum feedback for adjustments
    
    def collect_outcome_feedback(self, prediction_id: str, patient_id: str, outcome_data: Dict) -> bool:
        """Collect actual outcome data for prediction validation"""
        feedback_entry = {
            'prediction_id': prediction_id,
            'patient_id': patient_id,
            'actual_diagnosis': outcome_data.get('actual_diagnosis'),
            'treatment_effectiveness': outcome_data.get('treatment_effectiveness'),
            'recommendation_followed': outcome_data.get('recommendation_followed', False),
            'provider_notes': outcome_data.get('provider_notes', ''),
            'timestamp': datetime.now().isoformat(),
            'feedback_type': 'outcome'
        }
        
        # Store feedback
        key = f"feedback:{prediction_id}"
        self.db_service._set_cache(key, feedback_entry, ttl=86400 * 365)  # 1 year
        
        # Add to daily feedback aggregation
        daily_key = f"daily_feedback:{datetime.now().strftime('%Y-%m-%d')}"
        if self.db_service.redis_client:
            self.db_service.redis_client.lpush(daily_key, json.dumps(feedback_entry))
            self.db_service.redis_client.expire(daily_key, 86400 * 30)
        
        return True
    
    def collect_user_feedback(self, prediction_id: str, user_feedback: Dict) -> bool:
        """Collect user satisfaction feedback"""
        feedback_entry = {
            'prediction_id': prediction_id,
            'satisfaction_score': user_feedback.get('satisfaction_score', 0),  # 1-5 scale
            'helpfulness_score': user_feedback.get('helpfulness_score', 0),
            'accuracy_perception': user_feedback.get('accuracy_perception', 0),
            'recommendation_clarity': user_feedback.get('recommendation_clarity', 0),
            'would_recommend': user_feedback.get('would_recommend', False),
            'comments': user_feedback.get('comments', ''),
            'timestamp': datetime.now().isoformat(),
            'feedback_type': 'user_satisfaction'
        }
        
        key = f"user_feedback:{prediction_id}"
        self.db_service._set_cache(key, feedback_entry, ttl=86400 * 90)  # 90 days
        
        return True
    
    def analyze_prediction_accuracy(self, days: int = 30) -> Dict:
        """Analyze prediction accuracy from feedback"""
        if not self.db_service.redis_client:
            return {'error': 'Redis not available'}
        
        accuracy_data = []
        
        # Get feedback from last N days
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            daily_key = f"daily_feedback:{date}"
            
            feedback_list = self.db_service.redis_client.lrange(daily_key, 0, -1)
            
            for feedback_json in feedback_list:
                try:
                    feedback = json.loads(feedback_json)
                    if feedback.get('actual_diagnosis'):
                        accuracy_data.append(feedback)
                except:
                    continue
        
        if not accuracy_data:
            return {'message': 'No feedback data available'}
        
        # Calculate accuracy metrics
        total_predictions = len(accuracy_data)
        correct_predictions = sum(1 for f in accuracy_data 
                                if f.get('actual_diagnosis') == f.get('predicted_diagnosis'))
        
        accuracy_rate = correct_predictions / total_predictions if total_predictions > 0 else 0
        
        # Analyze by disease
        disease_accuracy = {}
        for feedback in accuracy_data:
            disease = feedback.get('predicted_diagnosis', 'Unknown')
            if disease not in disease_accuracy:
                disease_accuracy[disease] = {'correct': 0, 'total': 0}
            
            disease_accuracy[disease]['total'] += 1
            if feedback.get('actual_diagnosis') == disease:
                disease_accuracy[disease]['correct'] += 1
        
        # Calculate per-disease accuracy
        for disease in disease_accuracy:
            total = disease_accuracy[disease]['total']
            correct = disease_accuracy[disease]['correct']
            disease_accuracy[disease]['accuracy'] = correct / total if total > 0 else 0
        
        return {
            'overall_accuracy': accuracy_rate,
            'total_feedback_count': total_predictions,
            'disease_specific_accuracy': disease_accuracy,
            'analysis_period_days': days,
            'timestamp': datetime.now().isoformat()
        }
    
    def get_improvement_suggestions(self) -> List[Dict]:
        """Generate improvement suggestions based on feedback"""
        accuracy_analysis = self.analyze_prediction_accuracy(30)
        suggestions = []
        
        if 'disease_specific_accuracy' in accuracy_analysis:
            # Find diseases with low accuracy
            for disease, metrics in accuracy_analysis['disease_specific_accuracy'].items():
                if metrics['total'] >= 5 and metrics['accuracy'] < 0.7:
                    suggestions.append({
                        'type': 'low_accuracy',
                        'disease': disease,
                        'current_accuracy': metrics['accuracy'],
                        'suggestion': f"Consider retraining model for {disease} - accuracy only {metrics['accuracy']:.2f}",
                        'priority': 'high' if metrics['accuracy'] < 0.5 else 'medium'
                    })
        
        # Check overall accuracy
        overall_accuracy = accuracy_analysis.get('overall_accuracy', 0)
        if overall_accuracy < 0.8:
            suggestions.append({
                'type': 'overall_performance',
                'current_accuracy': overall_accuracy,
                'suggestion': f"Overall model accuracy is {overall_accuracy:.2f} - consider ensemble methods or retraining",
                'priority': 'high'
            })
        
        return suggestions
    
    def get_user_satisfaction_metrics(self, days: int = 30) -> Dict:
        """Analyze user satisfaction from feedback"""
        if not self.db_service.redis_client:
            return {'error': 'Redis not available'}
        
        # Get all user feedback keys
        pattern = "user_feedback:*"
        keys = self.db_service.redis_client.keys(pattern)
        
        satisfaction_scores = []
        helpfulness_scores = []
        accuracy_perceptions = []
        
        for key in keys:
            try:
                feedback_data = self.db_service._get_from_cache(key)
                if feedback_data:
                    # Check if feedback is within date range
                    feedback_date = datetime.fromisoformat(feedback_data['timestamp'])
                    if feedback_date >= datetime.now() - timedelta(days=days):
                        satisfaction_scores.append(feedback_data.get('satisfaction_score', 0))
                        helpfulness_scores.append(feedback_data.get('helpfulness_score', 0))
                        accuracy_perceptions.append(feedback_data.get('accuracy_perception', 0))
            except:
                continue
        
        if not satisfaction_scores:
            return {'message': 'No user feedback available'}
        
        return {
            'avg_satisfaction': np.mean(satisfaction_scores),
            'avg_helpfulness': np.mean(helpfulness_scores),
            'avg_accuracy_perception': np.mean(accuracy_perceptions),
            'total_responses': len(satisfaction_scores),
            'satisfaction_distribution': {
                'excellent': sum(1 for s in satisfaction_scores if s >= 4.5),
                'good': sum(1 for s in satisfaction_scores if 3.5 <= s < 4.5),
                'average': sum(1 for s in satisfaction_scores if 2.5 <= s < 3.5),
                'poor': sum(1 for s in satisfaction_scores if s < 2.5)
            }
        }
