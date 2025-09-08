import pickle
import os
from typing import Optional, Tuple

def load_model(model_path: str = 'models/svc.pkl'):
    """Load trained model from file"""
    try:
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        
        return model
    except Exception as e:
        print(f"Error loading model: {e}")
        return None

def load_label_encoder(encoder_path: str = 'models/label_encoder.pkl'):
    """Load label encoder from file"""
    try:
        if not os.path.exists(encoder_path):
            print(f"Label encoder not found: {encoder_path}")
            return None
        
        with open(encoder_path, 'rb') as f:
            encoder = pickle.load(f)
        
        return encoder
    except Exception as e:
        print(f"Error loading label encoder: {e}")
        return None

def ensure_model_exists() -> bool:
    """Ensure model file exists, create if not"""
    if not os.path.exists('models/svc.pkl'):
        print("Model not found. Training new model...")
        try:
            from train_model import train_and_save_model
            train_and_save_model()
            return True
        except Exception as e:
            print(f"Failed to train model: {e}")
            return False
    return True
