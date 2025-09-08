import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score
import pickle
import os
from datetime import datetime
from mlops.model_manager import ModelManager
from mlops.drift_detector import DriftDetector
import redis

class TrainingPipeline:
    def __init__(self, data_path="data/Training.csv"):
        self.data_path = data_path
        self.model_manager = ModelManager()
        self.redis_client = None
        try:
            self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        except:
            pass
        self.drift_detector = DriftDetector(self.redis_client)
    
    def load_and_preprocess_data(self):
        """Load and preprocess training data"""
        df = pd.read_csv(self.data_path)
        
        # Separate features and target
        X = df.drop('prognosis', axis=1)
        y = df['prognosis']
        
        # Encode target labels
        le = LabelEncoder()
        y_encoded = le.fit_transform(y)
        
        return X.values, y_encoded, le
    
    def train_model(self, X, y, model_params=None):
        """Train SVM model with given parameters"""
        if model_params is None:
            model_params = {'kernel': 'linear', 'C': 1.0}
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Train model
        model = SVC(probability=True, **model_params)
        model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        return model, accuracy, X_test, y_test
    
    def automated_training(self, force_retrain=False):
        """Automated training with drift detection"""
        result = {
            'timestamp': datetime.now().isoformat(),
            'training_triggered': False,
            'reason': None,
            'new_accuracy': None,
            'model_version': None
        }
        
        # Load current model for comparison
        current_model = self.model_manager.get_latest_model()
        
        # Load new data
        X, y, label_encoder = self.load_and_preprocess_data()
        
        # Check if retraining is needed
        if not force_retrain and current_model is not None:
            # Get reference data (simulate with subset)
            ref_size = min(1000, len(X) // 2)
            reference_data = X[:ref_size]
            current_data = X[ref_size:ref_size*2] if len(X) > ref_size*2 else X[ref_size:]
            
            # Detect drift
            drift_result = self.drift_detector.detect_feature_drift(reference_data, current_data)
            
            # Simulate performance monitoring (in production, use real predictions)
            sample_predictions = current_model.predict(current_data[:100])
            sample_actuals = y[ref_size:ref_size+100]
            performance_result = self.drift_detector.monitor_performance(
                sample_predictions.tolist(), sample_actuals.tolist()
            )
            
            # Check if retraining is needed
            retrain_decision = self.drift_detector.should_retrain(drift_result, performance_result)
            
            if not retrain_decision['should_retrain']:
                result['reason'] = 'no_drift_detected'
                return result
            
            result['reason'] = retrain_decision['reasons']
        else:
            result['reason'] = 'forced_retrain' if force_retrain else 'no_existing_model'
        
        # Train new model
        model, accuracy, X_test, y_test = self.train_model(X, y)
        
        # Log model with MLflow
        tags = {
            'training_type': 'automated',
            'trigger_reason': str(result['reason']),
            'data_size': str(len(X))
        }
        
        run_id, logged_accuracy = self.model_manager.log_model(
            model, X_test, y_test, 
            model_params={'kernel': 'linear', 'C': 1.0},
            tags=tags
        )
        
        # Promote to production if accuracy is good
        if accuracy > 0.85:
            version = self.model_manager.promote_model(run_id)
            result['model_version'] = version
            
            # Save model locally for immediate use
            os.makedirs('models', exist_ok=True)
            with open('models/svc.pkl', 'wb') as f:
                pickle.dump(model, f)
        
        result['training_triggered'] = True
        result['new_accuracy'] = accuracy
        
        return result
    
    def schedule_training_check(self):
        """Check if training should be scheduled (called by cron/scheduler)"""
        try:
            result = self.automated_training()
            
            # Log result to Redis for monitoring
            if self.redis_client:
                key = f"training_log:{datetime.now().strftime('%Y-%m-%d-%H')}"
                self.redis_client.set(key, str(result), ex=86400)
            
            return result
        except Exception as e:
            error_result = {
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'training_triggered': False
            }
            return error_result
