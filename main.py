#!/usr/bin/env python3
"""
MediCare AI - Main Application Entry Point
"""

import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
