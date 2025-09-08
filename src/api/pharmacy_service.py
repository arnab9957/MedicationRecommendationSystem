from flask import Flask, request, jsonify
import requests
import json
from datetime import datetime
from typing import Dict, List, Optional
import uuid

app = Flask(__name__)

class PharmacyIntegration:
    def __init__(self):
        self.pharmacy_apis = {
            'cvs': {
                'base_url': 'https://api.cvs.com/v1',
                'api_key': 'cvs_api_key_here'
            },
            'walgreens': {
                'base_url': 'https://api.walgreens.com/v1',
                'api_key': 'walgreens_api_key_here'
            },
            'goodrx': {
                'base_url': 'https://api.goodrx.com/v1',
                'api_key': 'goodrx_api_key_here'
            }
        }
    
    def check_medication_availability(self, medication_name: str, zip_code: str) -> List[Dict]:
        """Check medication availability across pharmacies"""
        results = []
        
        for pharmacy, config in self.pharmacy_apis.items():
            try:
                availability = self._check_single_pharmacy(pharmacy, medication_name, zip_code)
                results.extend(availability)
            except Exception as e:
                results.append({
                    'pharmacy': pharmacy,
                    'error': str(e),
                    'available': False
                })
        
        return sorted(results, key=lambda x: x.get('price', float('inf')))
    
    def _check_single_pharmacy(self, pharmacy: str, medication: str, zip_code: str) -> List[Dict]:
        """Check availability at single pharmacy chain"""
        # Mock data - replace with actual API calls
        mock_locations = [
            {
                'pharmacy': pharmacy,
                'location_id': f"{pharmacy}_001",
                'name': f"{pharmacy.title()} Pharmacy #001",
                'address': f"123 Main St, {zip_code}",
                'phone': '(555) 123-4567',
                'distance_miles': 0.5,
                'medication': medication,
                'available': True,
                'price': 25.99 if pharmacy == 'cvs' else 28.50 if pharmacy == 'walgreens' else 22.75,
                'generic_available': True,
                'generic_price': 12.99 if pharmacy == 'cvs' else 14.25 if pharmacy == 'walgreens' else 11.50,
                'insurance_accepted': True,
                'pickup_time': '2 hours',
                'last_updated': datetime.now().isoformat()
            },
            {
                'pharmacy': pharmacy,
                'location_id': f"{pharmacy}_002",
                'name': f"{pharmacy.title()} Pharmacy #002",
                'address': f"456 Oak Ave, {zip_code}",
                'phone': '(555) 234-5678',
                'distance_miles': 1.2,
                'medication': medication,
                'available': True,
                'price': 26.99 if pharmacy == 'cvs' else 29.50 if pharmacy == 'walgreens' else 23.75,
                'generic_available': True,
                'generic_price': 13.99 if pharmacy == 'cvs' else 15.25 if pharmacy == 'walgreens' else 12.50,
                'insurance_accepted': True,
                'pickup_time': '1 hour',
                'last_updated': datetime.now().isoformat()
            }
        ]
        
        return mock_locations
    
    def get_medication_pricing(self, medication_name: str, dosage: str = None) -> Dict:
        """Get comprehensive pricing information"""
        pricing_data = {
            'medication': medication_name,
            'dosage': dosage,
            'pricing': {
                'brand_name': {
                    'average_price': 27.50,
                    'price_range': {'min': 22.75, 'max': 32.99},
                    'insurance_copay_estimate': 15.00
                },
                'generic': {
                    'average_price': 13.25,
                    'price_range': {'min': 11.50, 'max': 16.99},
                    'insurance_copay_estimate': 5.00
                }
            },
            'savings_programs': [
                {
                    'program': 'GoodRx',
                    'discount_price': 19.99,
                    'savings_amount': 7.51
                },
                {
                    'program': 'Manufacturer Coupon',
                    'discount_price': 10.00,
                    'savings_amount': 17.50,
                    'eligibility': 'Uninsured patients only'
                }
            ],
            'last_updated': datetime.now().isoformat()
        }
        
        return pricing_data
    
    def send_prescription(self, prescription_data: Dict) -> Dict:
        """Send electronic prescription to pharmacy"""
        try:
            prescription = {
                'prescription_id': str(uuid.uuid4()),
                'patient_id': prescription_data.get('patient_id'),
                'medication': prescription_data.get('medication'),
                'dosage': prescription_data.get('dosage'),
                'quantity': prescription_data.get('quantity'),
                'refills': prescription_data.get('refills', 0),
                'pharmacy_id': prescription_data.get('pharmacy_id'),
                'prescriber_id': prescription_data.get('prescriber_id', 'medicare_ai_system'),
                'instructions': prescription_data.get('instructions', 'Take as directed'),
                'sent_at': datetime.now().isoformat(),
                'status': 'sent'
            }
            
            # Mock prescription sending - replace with actual e-prescribing API
            return {
                'status': 'success',
                'prescription_id': prescription['prescription_id'],
                'pharmacy_confirmation': f"RX_{uuid.uuid4().hex[:8].upper()}",
                'estimated_ready_time': '2 hours',
                'total_cost_estimate': 25.99
            }
        
        except Exception as e:
            return {'status': 'error', 'error': str(e)}
    
    def track_prescription(self, prescription_id: str) -> Dict:
        """Track prescription status"""
        # Mock tracking data
        statuses = ['sent', 'received', 'processing', 'ready', 'picked_up']
        current_status = 'ready'  # Mock current status
        
        return {
            'prescription_id': prescription_id,
            'status': current_status,
            'status_history': [
                {'status': 'sent', 'timestamp': (datetime.now()).isoformat()},
                {'status': 'received', 'timestamp': (datetime.now()).isoformat()},
                {'status': 'processing', 'timestamp': (datetime.now()).isoformat()},
                {'status': 'ready', 'timestamp': datetime.now().isoformat()}
            ],
            'pharmacy_info': {
                'name': 'CVS Pharmacy #001',
                'phone': '(555) 123-4567',
                'address': '123 Main St'
            },
            'pickup_instructions': 'Prescription ready for pickup. Please bring ID.',
            'last_updated': datetime.now().isoformat()
        }

pharmacy_integration = PharmacyIntegration()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'pharmacy_integration'})

@app.route('/pharmacy/availability', methods=['POST'])
def check_availability():
    """Check medication availability"""
    data = request.get_json()
    
    medication = data.get('medication')
    zip_code = data.get('zip_code')
    
    if not medication or not zip_code:
        return jsonify({'error': 'Medication and zip code required'}), 400
    
    availability = pharmacy_integration.check_medication_availability(medication, zip_code)
    
    return jsonify({
        'medication': medication,
        'zip_code': zip_code,
        'locations': availability,
        'total_locations': len([loc for loc in availability if loc.get('available')])
    })

@app.route('/pharmacy/pricing/<medication>')
def get_pricing(medication):
    """Get medication pricing information"""
    dosage = request.args.get('dosage')
    
    pricing = pharmacy_integration.get_medication_pricing(medication, dosage)
    return jsonify(pricing)

@app.route('/pharmacy/prescription/send', methods=['POST'])
def send_prescription():
    """Send electronic prescription"""
    data = request.get_json()
    
    required_fields = ['patient_id', 'medication', 'dosage', 'quantity', 'pharmacy_id']
    if not all(field in data for field in required_fields):
        return jsonify({'error': 'Missing required fields'}), 400
    
    result = pharmacy_integration.send_prescription(data)
    return jsonify(result)

@app.route('/pharmacy/prescription/<prescription_id>/track')
def track_prescription(prescription_id):
    """Track prescription status"""
    tracking_info = pharmacy_integration.track_prescription(prescription_id)
    return jsonify(tracking_info)

@app.route('/pharmacy/search')
def search_pharmacies():
    """Search for nearby pharmacies"""
    zip_code = request.args.get('zip_code')
    radius = request.args.get('radius', 5, type=int)
    
    if not zip_code:
        return jsonify({'error': 'Zip code required'}), 400
    
    # Mock pharmacy search results
    pharmacies = [
        {
            'id': 'cvs_001',
            'name': 'CVS Pharmacy #001',
            'chain': 'CVS',
            'address': f'123 Main St, {zip_code}',
            'phone': '(555) 123-4567',
            'distance_miles': 0.5,
            'hours': '8:00 AM - 10:00 PM',
            'services': ['prescription_pickup', 'immunizations', 'health_screening'],
            'accepts_insurance': True
        },
        {
            'id': 'walgreens_001',
            'name': 'Walgreens #001',
            'chain': 'Walgreens',
            'address': f'456 Oak Ave, {zip_code}',
            'phone': '(555) 234-5678',
            'distance_miles': 1.2,
            'hours': '7:00 AM - 11:00 PM',
            'services': ['prescription_pickup', 'immunizations', 'photo_services'],
            'accepts_insurance': True
        }
    ]
    
    return jsonify({
        'zip_code': zip_code,
        'radius_miles': radius,
        'pharmacies': pharmacies
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5011)
