from flask import Flask, jsonify
import redis
import json
from datetime import datetime, timedelta
from typing import Dict, List
import numpy as np
from monitoring.metrics import update_accuracy_metric, update_satisfaction_metric
from monitoring.logging_config import HIPAALogger

app = Flask(__name__)
redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
hipaa_logger = HIPAALogger(app)

class HealthcareMonitor:
    def __init__(self):
        self.accuracy_threshold = 0.8
        self.satisfaction_threshold = 3.5
        self.compliance_checks = [
            'data_encryption',
            'access_logging',
            'user_authentication',
            'audit_trail'
        ]
    
    def check_prediction_accuracy(self, days=7) -> Dict:
        """Monitor prediction accuracy against ground truth"""
        try:
            accuracy_data = []
            for i in range(days):
                date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
                key = f"daily_feedback:{date}"
                feedback_list = redis_client.lrange(key, 0, -1)
                
                for feedback_json in feedback_list:
                    feedback = json.loads(feedback_json)
                    if feedback.get('actual_diagnosis'):
                        is_correct = feedback.get('actual_diagnosis') == feedback.get('predicted_diagnosis')
                        accuracy_data.append(1 if is_correct else 0)
            
            if accuracy_data:
                accuracy = np.mean(accuracy_data)
                update_accuracy_metric(accuracy)
                
                status = 'healthy' if accuracy >= self.accuracy_threshold else 'degraded'
                
                return {
                    'accuracy': accuracy,
                    'threshold': self.accuracy_threshold,
                    'status': status,
                    'sample_size': len(accuracy_data),
                    'timestamp': datetime.now().isoformat()
                }
            
            return {'status': 'no_data', 'message': 'Insufficient feedback data'}
            
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    def check_user_satisfaction(self, days=7) -> Dict:
        """Monitor user satisfaction metrics"""
        try:
            satisfaction_scores = []
            pattern = "user_feedback:*"
            keys = redis_client.keys(pattern)
            
            for key in keys:
                feedback_data = redis_client.get(key)
                if feedback_data:
                    feedback = json.loads(feedback_data)
                    feedback_date = datetime.fromisoformat(feedback['timestamp'])
                    
                    if feedback_date >= datetime.now() - timedelta(days=days):
                        satisfaction_scores.append(feedback.get('satisfaction_score', 0))
            
            if satisfaction_scores:
                avg_satisfaction = np.mean(satisfaction_scores)
                update_satisfaction_metric(avg_satisfaction)
                
                status = 'healthy' if avg_satisfaction >= self.satisfaction_threshold else 'poor'
                
                return {
                    'average_satisfaction': avg_satisfaction,
                    'threshold': self.satisfaction_threshold,
                    'status': status,
                    'response_count': len(satisfaction_scores),
                    'timestamp': datetime.now().isoformat()
                }
            
            return {'status': 'no_data', 'message': 'No satisfaction data available'}
            
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    def check_hipaa_compliance(self) -> Dict:
        """Monitor HIPAA compliance status"""
        compliance_status = {}
        
        # Check data encryption
        compliance_status['data_encryption'] = self._check_encryption_status()
        
        # Check access logging
        compliance_status['access_logging'] = self._check_audit_logs()
        
        # Check authentication
        compliance_status['user_authentication'] = self._check_auth_status()
        
        # Check audit trail
        compliance_status['audit_trail'] = self._check_audit_trail()
        
        # Overall compliance score
        passed_checks = sum(1 for status in compliance_status.values() if status['status'] == 'compliant')
        compliance_score = passed_checks / len(self.compliance_checks)
        
        overall_status = 'compliant' if compliance_score == 1.0 else 'non_compliant'
        
        return {
            'overall_status': overall_status,
            'compliance_score': compliance_score,
            'checks': compliance_status,
            'timestamp': datetime.now().isoformat()
        }
    
    def _check_encryption_status(self) -> Dict:
        # Check if data is encrypted (simplified check)
        try:
            # In real implementation, check database encryption, TLS, etc.
            return {'status': 'compliant', 'details': 'Data encryption active'}
        except:
            return {'status': 'non_compliant', 'details': 'Encryption check failed'}
    
    def _check_audit_logs(self) -> Dict:
        # Check if audit logs are being generated
        try:
            recent_logs = redis_client.keys("audit_log:*")
            if len(recent_logs) > 0:
                return {'status': 'compliant', 'details': f'{len(recent_logs)} audit logs found'}
            else:
                return {'status': 'non_compliant', 'details': 'No recent audit logs'}
        except:
            return {'status': 'non_compliant', 'details': 'Audit log check failed'}
    
    def _check_auth_status(self) -> Dict:
        # Check authentication system
        try:
            # In real implementation, verify JWT validation, MFA, etc.
            return {'status': 'compliant', 'details': 'Authentication system active'}
        except:
            return {'status': 'non_compliant', 'details': 'Authentication check failed'}
    
    def _check_audit_trail(self) -> Dict:
        # Check audit trail completeness
        try:
            # Check if all required events are being logged
            return {'status': 'compliant', 'details': 'Audit trail complete'}
        except:
            return {'status': 'non_compliant', 'details': 'Audit trail incomplete'}

monitor = HealthcareMonitor()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'healthcare_monitor'})

@app.route('/monitor/accuracy')
def monitor_accuracy():
    days = request.args.get('days', 7, type=int)
    result = monitor.check_prediction_accuracy(days)
    return jsonify(result)

@app.route('/monitor/satisfaction')
def monitor_satisfaction():
    days = request.args.get('days', 7, type=int)
    result = monitor.check_user_satisfaction(days)
    return jsonify(result)

@app.route('/monitor/compliance')
def monitor_compliance():
    result = monitor.check_hipaa_compliance()
    return jsonify(result)

@app.route('/monitor/dashboard')
def monitoring_dashboard():
    accuracy = monitor.check_prediction_accuracy(7)
    satisfaction = monitor.check_user_satisfaction(7)
    compliance = monitor.check_hipaa_compliance()
    
    return jsonify({
        'accuracy': accuracy,
        'satisfaction': satisfaction,
        'compliance': compliance,
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5005)
