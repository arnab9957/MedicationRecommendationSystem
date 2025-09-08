#!/usr/bin/env python3

import sys
sys.path.append('.')
from utils.model_loader import load_model, ensure_model_exists
import numpy as np

def test_model():
    print("Testing model loading...")
    
    # Ensure model exists
    if ensure_model_exists():
        print("✓ Model file exists")
    else:
        print("✗ Failed to create model")
        return False
    
    # Load model
    model = load_model()
    if model:
        print("✓ Model loaded successfully")
    else:
        print("✗ Failed to load model")
        return False
    
    # Test prediction
    try:
        # Sample input: headache and fever
        test_input = np.array([[1, 1, 0, 0, 0, 0, 0, 0, 0, 0]])
        prediction = model.predict(test_input)[0]
        confidence = max(model.predict_proba(test_input)[0])
        
        print(f"✓ Test prediction: {prediction}, confidence: {confidence:.2f}")
        return True
    except Exception as e:
        print(f"✗ Prediction failed: {e}")
        return False

if __name__ == '__main__':
    success = test_model()
    sys.exit(0 if success else 1)
