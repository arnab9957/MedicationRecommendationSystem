import mlflow
import mlflow.sklearn
import pickle
import numpy as np
from sklearn.metrics import accuracy_score, classification_report
from datetime import datetime
import os
import json

class ModelManager:
    def __init__(self, tracking_uri="sqlite:///mlflow.db"):
        mlflow.set_tracking_uri(tracking_uri)
        self.experiment_name = "medicare-prediction"
        mlflow.set_experiment(self.experiment_name)
    
    def log_model(self, model, X_test, y_test, model_params=None, tags=None):
        """Log model with performance metrics"""
        with mlflow.start_run():
            # Log parameters
            if model_params:
                mlflow.log_params(model_params)
            
            # Log model
            mlflow.sklearn.log_model(model, "model")
            
            # Calculate and log metrics
            y_pred = model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            
            mlflow.log_metric("accuracy", accuracy)
            mlflow.log_metric("timestamp", datetime.now().timestamp())
            
            # Log tags
            if tags:
                mlflow.set_tags(tags)
            
            # Log classification report
            report = classification_report(y_test, y_pred, output_dict=True)
            mlflow.log_dict(report, "classification_report.json")
            
            run_id = mlflow.active_run().info.run_id
            return run_id, accuracy
    
    def get_latest_model(self):
        """Get the latest production model"""
        try:
            client = mlflow.tracking.MlflowClient()
            latest_version = client.get_latest_versions(
                name="medicare-model", 
                stages=["Production"]
            )
            if latest_version:
                return mlflow.sklearn.load_model(
                    f"models:/{latest_version[0].name}/{latest_version[0].version}"
                )
        except:
            pass
        return None
    
    def promote_model(self, run_id, stage="Production"):
        """Promote model to production stage"""
        model_uri = f"runs:/{run_id}/model"
        mlflow.register_model(model_uri, "medicare-model")
        
        client = mlflow.tracking.MlflowClient()
        latest_version = client.get_latest_versions("medicare-model")[0]
        client.transition_model_version_stage(
            name="medicare-model",
            version=latest_version.version,
            stage=stage
        )
        return latest_version.version
    
    def get_model_metrics(self, days=30):
        """Get model performance metrics over time"""
        client = mlflow.tracking.MlflowClient()
        experiment = client.get_experiment_by_name(self.experiment_name)
        
        runs = client.search_runs(
            experiment_ids=[experiment.experiment_id],
            max_results=100,
            order_by=["start_time DESC"]
        )
        
        metrics = []
        for run in runs:
            if run.data.metrics.get('accuracy'):
                metrics.append({
                    'run_id': run.info.run_id,
                    'accuracy': run.data.metrics['accuracy'],
                    'timestamp': run.data.metrics.get('timestamp', 0),
                    'start_time': run.info.start_time
                })
        
        return metrics[:days]
