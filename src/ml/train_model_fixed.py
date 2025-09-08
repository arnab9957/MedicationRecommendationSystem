import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score
import pickle
import os

def train_and_save_model():
    """Train SVM model using actual data structure"""
    
    # Create models directory
    os.makedirs('models', exist_ok=True)
    
    # Check if actual training data exists
    if os.path.exists('data/Training.csv'):
        print("Using existing training data...")
        df = pd.read_csv('data/Training.csv')
    else:
        print("Training data not found. Please ensure data/Training.csv exists.")
        return None, None, 0
    
    # Separate features and target
    X = df.drop('prognosis', axis=1)
    y = df['prognosis']
    
    print(f"Training data shape: {X.shape}")
    print(f"Number of classes: {len(y.unique())}")
    
    # Encode target labels
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    # Train SVM model
    print("Training SVM model...")
    svc = SVC(kernel='linear', probability=True, random_state=42)
    svc.fit(X_train, y_train)
    
    # Evaluate model
    y_pred = svc.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"Model accuracy: {accuracy:.4f}")
    
    # Save model
    with open('models/svc.pkl', 'wb') as f:
        pickle.dump(svc, f)
    
    # Save label encoder
    with open('models/label_encoder.pkl', 'wb') as f:
        pickle.dump(le, f)
    
    # Save feature names for reference
    with open('models/feature_names.pkl', 'wb') as f:
        pickle.dump(list(X.columns), f)
    
    print("Model saved to models/svc.pkl")
    print("Label encoder saved to models/label_encoder.pkl")
    print("Feature names saved to models/feature_names.pkl")
    
    return svc, le, accuracy

if __name__ == '__main__':
    train_and_save_model()
