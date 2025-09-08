from flask import Flask, request, jsonify
import sys
sys.path.append('/app')
from database.service import DatabaseService

app = Flask(__name__)
db_service = DatabaseService()

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'database_connected': db_service.redis_client is not None
    })

@app.route('/recommendations/<disease>')
def get_recommendations(disease):
    try:
        # Get recommendations from database with caching
        recommendations = db_service.get_recommendations(disease)
        
        if not recommendations:
            return jsonify({'error': 'Disease not found'}), 404
        
        return jsonify(recommendations)
    
    except Exception as e:
        return jsonify({'error': f'Failed to get recommendations: {str(e)}'}), 500

@app.route('/disease/<disease_name>')
def get_disease_info(disease_name):
    try:
        disease_info = db_service.get_disease_by_name(disease_name)
        
        if not disease_info:
            return jsonify({'error': 'Disease not found'}), 404
        
        return jsonify(disease_info)
    
    except Exception as e:
        return jsonify({'error': f'Failed to get disease info: {str(e)}'}), 500

@app.route('/cache/warm', methods=['POST'])
def warm_cache():
    """Pre-load frequently accessed data into cache"""
    try:
        # Common diseases to pre-cache
        common_diseases = [
            'Common Cold', 'Diabetes', 'Hypertension', 'Migraine',
            'Allergy', 'GERD', 'Fungal infection'
        ]
        
        cached_count = 0
        for disease in common_diseases:
            recommendations = db_service.get_recommendations(disease)
            if recommendations:
                cached_count += 1
        
        # Pre-cache symptom mapping
        db_service.get_symptom_mapping()
        
        return jsonify({
            'message': f'Cache warmed for {cached_count} diseases',
            'cached_diseases': cached_count
        })
    
    except Exception as e:
        return jsonify({'error': f'Failed to warm cache: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003)
