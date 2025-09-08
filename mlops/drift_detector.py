import numpy as np
from scipy import stats
from sklearn.metrics import accuracy_score
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import redis

class DriftDetector:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self.drift_threshold = 0.05  # p-value threshold
        self.performance_threshold = 0.8  # minimum accuracy
        
    def detect_feature_drift(self, reference_data: np.ndarray, current_data: np.ndarray) -> Dict:
        """Detect drift using Kolmogorov-Smirnov test"""
        drift_results = {}
        
        for i in range(reference_data.shape[1]):
            ref_feature = reference_data[:, i]
            curr_feature = current_data[:, i]
            
            # KS test for distribution comparison
            ks_stat, p_value = stats.ks_2samp(ref_feature, curr_feature)
            
            drift_results[f'feature_{i}'] = {
                'ks_statistic': ks_stat,
                'p_value': p_value,
                'drift_detected': p_value < self.drift_threshold
            }
        
        # Overall drift score
        drift_score = np.mean([r['ks_statistic'] for r in drift_results.values()])
        drift_detected = any([r['drift_detected'] for r in drift_results.values()])
        
        return {
            'drift_detected': drift_detected,
            'drift_score': drift_score,
            'feature_results': drift_results,
            'timestamp': datetime.now().isoformat()
        }
    
    def detect_prediction_drift(self, reference_predictions: List, current_predictions: List) -> Dict:
        """Detect drift in prediction distributions"""
        ref_dist = np.bincount(reference_predictions)
        curr_dist = np.bincount(current_predictions, minlength=len(ref_dist))
        
        # Chi-square test for distribution comparison
        chi2_stat, p_value = stats.chisquare(curr_dist, ref_dist)
        
        return {
            'prediction_drift_detected': p_value < self.drift_threshold,
            'chi2_statistic': chi2_stat,
            'p_value': p_value,
            'timestamp': datetime.now().isoformat()
        }
    
    def monitor_performance(self, predictions: List, actuals: List) -> Dict:
        """Monitor model performance degradation"""
        if len(predictions) != len(actuals) or len(predictions) == 0:
            return {'error': 'Invalid input data'}
        
        accuracy = accuracy_score(actuals, predictions)
        performance_degraded = accuracy < self.performance_threshold
        
        result = {
            'accuracy': accuracy,
            'performance_degraded': performance_degraded,
            'threshold': self.performance_threshold,
            'timestamp': datetime.now().isoformat()
        }
        
        # Store in Redis for trending
        if self.redis_client:
            key = f"performance:{datetime.now().strftime('%Y-%m-%d')}"
            self.redis_client.lpush(key, json.dumps(result))
            self.redis_client.expire(key, 86400 * 30)  # 30 days
        
        return result
    
    def get_performance_trend(self, days: int = 7) -> List[Dict]:
        """Get performance trend over specified days"""
        if not self.redis_client:
            return []
        
        trend = []
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            key = f"performance:{date}"
            
            data = self.redis_client.lrange(key, 0, -1)
            if data:
                daily_metrics = [json.loads(d) for d in data]
                avg_accuracy = np.mean([m['accuracy'] for m in daily_metrics])
                trend.append({
                    'date': date,
                    'accuracy': avg_accuracy,
                    'sample_count': len(daily_metrics)
                })
        
        return sorted(trend, key=lambda x: x['date'])
    
    def should_retrain(self, drift_result: Dict, performance_result: Dict) -> Dict:
        """Determine if model should be retrained"""
        retrain_reasons = []
        
        if drift_result.get('drift_detected'):
            retrain_reasons.append('data_drift')
        
        if performance_result.get('performance_degraded'):
            retrain_reasons.append('performance_degradation')
        
        # Check trend
        trend = self.get_performance_trend(7)
        if len(trend) >= 3:
            recent_accuracies = [t['accuracy'] for t in trend[-3:]]
            if all(recent_accuracies[i] > recent_accuracies[i+1] for i in range(len(recent_accuracies)-1)):
                retrain_reasons.append('declining_trend')
        
        return {
            'should_retrain': len(retrain_reasons) > 0,
            'reasons': retrain_reasons,
            'timestamp': datetime.now().isoformat()
        }
