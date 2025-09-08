import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score
import pickle
import os

def train_and_save_model():
    """Train SVM model and save to models directory"""
    
    # Create models directory
    os.makedirs('models', exist_ok=True)
    
    # Create sample training data if CSV doesn't exist
    if not os.path.exists('data/Training.csv'):
        os.makedirs('data', exist_ok=True)
        
        # Sample symptoms and diseases
        symptoms = ['headache', 'fever', 'cough', 'nausea', 'fatigue', 'dizziness', 
                   'chest_pain', 'back_pain', 'stomach_pain', 'joint_pain']
        diseases = ['Common Cold', 'Migraine', 'Fever', 'Gastroenteritis', 'Hypertension']
        
        # Generate sample data
        data = []
        for _ in range(1000):
            row = {}
            # Random symptoms (0 or 1)
            for symptom in symptoms:
                row[symptom] = np.random.choice([0, 1], p=[0.7, 0.3])
            
            # Assign disease based on symptom patterns
            if row['headache'] and row['nausea']:
                row['prognosis'] = 'Migraine'
            elif row['fever'] and row['cough']:
                row['prognosis'] = 'Common Cold'
            elif row['fever'] and not row['cough']:
                row['prognosis'] = 'Fever'
            elif row['stomach_pain'] and row['nausea']:
                row['prognosis'] = 'Gastroenteritis'
            else:
                row['prognosis'] = np.random.choice(diseases)
            
            data.append(row)
        
        df = pd.DataFrame(data)
        df.to_csv('data/Training.csv', index=False)
        print("Created sample training data")
    
    # Load training data
    df = pd.read_csv('data/Training.csv')
    
    # Separate features and target
    X = df.drop('prognosis', axis=1)
    y = df['prognosis']
    
    # Encode target labels
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    # Train SVM model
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
    
    print("Model saved to models/svc.pkl")
    print("Label encoder saved to models/label_encoder.pkl")
    
    return svc, le, accuracy

if __name__ == '__main__':
    train_and_save_model()
