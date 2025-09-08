from flask import Flask, request, jsonify
import sys
import os
sys.path.append('/app')
from mlops.model_manager import ModelManager
from mlops.drift_detector import DriftDetector
from mlops.training_pipeline import TrainingPipeline
import redis
import json
from datetime import datetime

app = Flask(__name__)

# Initialize components
model_manager = ModelManager()
redis_client = None
try:
    redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
except:
    pass

drift_detector = DriftDetector(redis_client)
training_pipeline = TrainingPipeline()

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'mlflow_connected': True,
        'redis_connected': redis_client is not None
    })

@app.route('/models/current')
def get_current_model():
    """Get current production model info"""
    try:
        metrics = model_manager.get_model_metrics(days=1)
        latest = metrics[0] if metrics else None
        
        return jsonify({
            'model_info': latest,
            'status': 'active' if latest else 'no_model'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/models/metrics')
def get_model_metrics():
    """Get model performance metrics"""
    days = request.args.get('days', 30, type=int)
    try:
        metrics = model_manager.get_model_metrics(days)
        trend = drift_detector.get_performance_trend(days)
        
        return jsonify({
            'training_metrics': metrics,
            'performance_trend': trend
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/drift/check', methods=['POST'])
def check_drift():
    """Check for data drift"""
    try:
        data = request.get_json()
        reference_data = data.get('reference_data')
        current_data = data.get('current_data')
        
        if not reference_data or not current_data:
            return jsonify({'error': 'Reference and current data required'}), 400
        
        import numpy as np
        ref_array = np.array(reference_data)
        curr_array = np.array(current_data)
        
        drift_result = drift_detector.detect_feature_drift(ref_array, curr_array)
        
        return jsonify(drift_result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/performance/log', methods=['POST'])
def log_performance():
    """Log model performance"""
    try:
        data = request.get_json()
        predictions = data.get('predictions', [])
        actuals = data.get('actuals', [])
        
        if not predictions or not actuals:
            return jsonify({'error': 'Predictions and actuals required'}), 400
        
        result = drift_detector.monitor_performance(predictions, actuals)
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/training/trigger', methods=['POST'])
def trigger_training():
    """Manually trigger model retraining"""
    try:
        force = request.json.get('force', False) if request.json else False
        result = training_pipeline.automated_training(force_retrain=force)
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/training/schedule')
def schedule_training():
    """Scheduled training check (called by cron)"""
    try:
        result = training_pipeline.schedule_training_check()
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/alerts/status')
def get_alerts():
    """Get current alerts and warnings"""
    try:
        alerts = []
        
        # Check recent performance
        trend = drift_detector.get_performance_trend(7)
        if trend:
            latest_accuracy = trend[-1]['accuracy']
            if latest_accuracy < 0.8:
                alerts.append({
                    'type': 'performance',
                    'severity': 'high',
                    'message': f'Model accuracy dropped to {latest_accuracy:.2f}',
                    'timestamp': datetime.now().isoformat()
                })
        
        # Check for training logs
        if redis_client:
            today_key = f"training_log:{datetime.now().strftime('%Y-%m-%d')}*"
            keys = redis_client.keys(today_key)
            if not keys:
                alerts.append({
                    'type': 'training',
                    'severity': 'medium',
                    'message': 'No training checks performed today',
                    'timestamp': datetime.now().isoformat()
                })
        
        return jsonify({
            'alerts': alerts,
            'alert_count': len(alerts)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5004)
