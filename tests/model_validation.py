import pickle
import pandas as pd
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
import json
import sys

def validate_model():
    """Validate model performance against minimum thresholds"""
    
    # Load model
    try:
        with open('models/svc.pkl', 'rb') as f:
            model = pickle.load(f)
    except FileNotFoundError:
        print("Model file not found")
        sys.exit(1)
    
    # Load test data
    try:
        df = pd.read_csv('data/Training.csv')
        X = df.drop('prognosis', axis=1).values
        y = df['prognosis'].values
        
        # Split for validation
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
    except FileNotFoundError:
        print("Training data not found")
        sys.exit(1)
    
    # Make predictions
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    # Performance thresholds
    MIN_ACCURACY = 0.85
    MIN_PRECISION = 0.80
    MIN_RECALL = 0.80
    
    # Calculate metrics
    report = classification_report(y_test, y_pred, output_dict=True)
    avg_precision = report['weighted avg']['precision']
    avg_recall = report['weighted avg']['recall']
    
    # Validation results
    validation_results = {
        'accuracy': accuracy,
        'precision': avg_precision,
        'recall': avg_recall,
        'min_accuracy_threshold': MIN_ACCURACY,
        'min_precision_threshold': MIN_PRECISION,
        'min_recall_threshold': MIN_RECALL,
        'validation_passed': (
            accuracy >= MIN_ACCURACY and
            avg_precision >= MIN_PRECISION and
            avg_recall >= MIN_RECALL
        ),
        'timestamp': pd.Timestamp.now().isoformat()
    }
    
    # Save metrics
    with open('model_metrics.json', 'w') as f:
        json.dump(validation_results, f, indent=2)
    
    # Print results
    print(f"Model Validation Results:")
    print(f"Accuracy: {accuracy:.4f} (min: {MIN_ACCURACY})")
    print(f"Precision: {avg_precision:.4f} (min: {MIN_PRECISION})")
    print(f"Recall: {avg_recall:.4f} (min: {MIN_RECALL})")
    print(f"Validation: {'PASSED' if validation_results['validation_passed'] else 'FAILED'}")
    
    # Exit with error if validation fails
    if not validation_results['validation_passed']:
        print("Model validation failed - deployment blocked")
        sys.exit(1)
    
    print("Model validation passed - ready for deployment")

if __name__ == "__main__":
    validate_model()
