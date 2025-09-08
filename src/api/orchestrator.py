from flask import Flask, request, jsonify
import requests
import asyncio
import aiohttp
from datetime import datetime
from typing import Dict, List
import json

app = Flask(__name__)

class IntegrationOrchestrator:
    def __init__(self):
        self.services = {
            'fhir': 'http://fhir-service:5007',
            'hl7': 'http://hl7-service:5008',
            'webhook': 'http://webhook-service:5009',
            'telemedicine': 'http://telemedicine-service:5010',
            'pharmacy': 'http://pharmacy-service:5011',
            'insurance': 'http://insurance-service:5012'
        }
    
    def process_complete_workflow(self, patient_data: Dict, prediction_result: Dict) -> Dict:
        """Process complete healthcare integration workflow"""
        workflow_result = {
            'workflow_id': f"wf_{int(datetime.now().timestamp())}",
            'patient_id': patient_data.get('patient_id'),
            'started_at': datetime.now().isoformat(),
            'steps': {}
        }
        
        try:
            # Step 1: Create FHIR patient record
            fhir_result = self._create_fhir_records(patient_data, prediction_result)
            workflow_result['steps']['fhir_creation'] = fhir_result
            
            # Step 2: Send HL7 message
            hl7_result = self._send_hl7_message(patient_data, prediction_result)
            workflow_result['steps']['hl7_messaging'] = hl7_result
            
            # Step 3: Check insurance coverage
            insurance_result = self._verify_insurance_coverage(patient_data, prediction_result)
            workflow_result['steps']['insurance_verification'] = insurance_result
            
            # Step 4: Check pharmacy availability
            pharmacy_result = self._check_pharmacy_options(patient_data, prediction_result)
            workflow_result['steps']['pharmacy_check'] = pharmacy_result
            
            # Step 5: Schedule telemedicine if needed
            if prediction_result.get('requires_review'):
                telemedicine_result = self._schedule_telemedicine(patient_data, prediction_result)
                workflow_result['steps']['telemedicine_scheduling'] = telemedicine_result
            
            # Step 6: Send webhooks
            webhook_result = self._send_webhooks(patient_data, prediction_result)
            workflow_result['steps']['webhook_notifications'] = webhook_result
            
            workflow_result['status'] = 'completed'
            workflow_result['completed_at'] = datetime.now().isoformat()
            
        except Exception as e:
            workflow_result['status'] = 'failed'
            workflow_result['error'] = str(e)
            workflow_result['failed_at'] = datetime.now().isoformat()
        
        return workflow_result
    
    def _create_fhir_records(self, patient_data: Dict, prediction_result: Dict) -> Dict:
        """Create FHIR patient and observation records"""
        try:
            # Create patient
            patient_response = requests.post(
                f"{self.services['fhir']}/fhir/patient",
                json=patient_data,
                timeout=30
            )
            
            # Create observation
            observation_data = {
                'patient_id': patient_data.get('patient_id'),
                'symptoms': prediction_result.get('symptoms', []),
                'prediction': prediction_result
            }
            
            observation_response = requests.post(
                f"{self.services['fhir']}/fhir/observation",
                json=observation_data,
                timeout=30
            )
            
            return {
                'status': 'success',
                'patient_created': patient_response.status_code == 200,
                'observation_created': observation_response.status_code == 200
            }
        
        except Exception as e:
            return {'status': 'error', 'error': str(e)}
    
    def _send_hl7_message(self, patient_data: Dict, prediction_result: Dict) -> Dict:
        """Send HL7 ORU message with results"""
        try:
            hl7_data = {
                'patient_data': patient_data,
                'results': prediction_result
            }
            
            response = requests.post(
                f"{self.services['hl7']}/hl7/send-results",
                json=hl7_data,
                timeout=30
            )
            
            return {
                'status': 'success' if response.status_code == 200 else 'error',
                'hl7_message_sent': response.status_code == 200,
                'response': response.json() if response.status_code == 200 else None
            }
        
        except Exception as e:
            return {'status': 'error', 'error': str(e)}
    
    def _verify_insurance_coverage(self, patient_data: Dict, prediction_result: Dict) -> Dict:
        """Verify insurance and check medication coverage"""
        try:
            # Verify eligibility
            insurance_data = patient_data.get('insurance', {})
            if not insurance_data:
                return {'status': 'skipped', 'reason': 'No insurance information provided'}
            
            eligibility_response = requests.post(
                f"{self.services['insurance']}/insurance/verify",
                json=insurance_data,
                timeout=30
            )
            
            # Check medication coverage if medications recommended
            coverage_results = []
            medications = prediction_result.get('medications', [])
            
            for medication in medications:
                coverage_response = requests.post(
                    f"{self.services['insurance']}/insurance/medication-coverage",
                    json={
                        'medication': medication,
                        'insurance_data': insurance_data
                    },
                    timeout=30
                )
                
                if coverage_response.status_code == 200:
                    coverage_results.append(coverage_response.json())
            
            return {
                'status': 'success',
                'eligibility_verified': eligibility_response.status_code == 200,
                'medication_coverage': coverage_results
            }
        
        except Exception as e:
            return {'status': 'error', 'error': str(e)}
    
    def _check_pharmacy_options(self, patient_data: Dict, prediction_result: Dict) -> Dict:
        """Check pharmacy availability and pricing"""
        try:
            medications = prediction_result.get('medications', [])
            if not medications:
                return {'status': 'skipped', 'reason': 'No medications to check'}
            
            zip_code = patient_data.get('zip_code', '12345')
            pharmacy_results = []
            
            for medication in medications:
                availability_response = requests.post(
                    f"{self.services['pharmacy']}/pharmacy/availability",
                    json={
                        'medication': medication,
                        'zip_code': zip_code
                    },
                    timeout=30
                )
                
                if availability_response.status_code == 200:
                    pharmacy_results.append(availability_response.json())
            
            return {
                'status': 'success',
                'pharmacy_options': pharmacy_results
            }
        
        except Exception as e:
            return {'status': 'error', 'error': str(e)}
    
    def _schedule_telemedicine(self, patient_data: Dict, prediction_result: Dict) -> Dict:
        """Schedule telemedicine consultation if needed"""
        try:
            consultation_data = {
                'patient_id': patient_data.get('patient_id'),
                'patient_name': patient_data.get('name', 'Patient'),
                'platform': 'doxy',
                'scheduled_time': (datetime.now()).isoformat(),
                'chief_complaint': f"Follow-up for AI assessment: {prediction_result.get('prediction')}"
            }
            
            response = requests.post(
                f"{self.services['telemedicine']}/telemedicine/schedule",
                json=consultation_data,
                timeout=30
            )
            
            return {
                'status': 'success' if response.status_code == 200 else 'error',
                'consultation_scheduled': response.status_code == 200,
                'consultation_details': response.json() if response.status_code == 200 else None
            }
        
        except Exception as e:
            return {'status': 'error', 'error': str(e)}
    
    def _send_webhooks(self, patient_data: Dict, prediction_result: Dict) -> Dict:
        """Send webhook notifications"""
        try:
            webhook_data = {
                'event': 'prediction.completed',
                'data': {
                    'patient_id': patient_data.get('patient_id'),
                    'prediction': prediction_result.get('prediction'),
                    'confidence': prediction_result.get('confidence_score'),
                    'requires_review': prediction_result.get('requires_review', False)
                }
            }
            
            response = requests.post(
                f"{self.services['webhook']}/webhooks/send",
                json=webhook_data,
                timeout=30
            )
            
            return {
                'status': 'success' if response.status_code == 200 else 'error',
                'webhooks_sent': response.json().get('webhooks_sent', 0) if response.status_code == 200 else 0
            }
        
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

orchestrator = IntegrationOrchestrator()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'integration_orchestrator'})

@app.route('/integrate/complete-workflow', methods=['POST'])
def complete_workflow():
    """Execute complete integration workflow"""
    data = request.get_json()
    
    patient_data = data.get('patient_data', {})
    prediction_result = data.get('prediction_result', {})
    
    if not patient_data or not prediction_result:
        return jsonify({'error': 'Patient data and prediction result required'}), 400
    
    workflow_result = orchestrator.process_complete_workflow(patient_data, prediction_result)
    return jsonify(workflow_result)

@app.route('/integrate/services/status')
def get_services_status():
    """Get status of all integration services"""
    status_results = {}
    
    for service_name, service_url in orchestrator.services.items():
        try:
            response = requests.get(f"{service_url}/health", timeout=10)
            status_results[service_name] = {
                'status': 'healthy' if response.status_code == 200 else 'unhealthy',
                'response_time': response.elapsed.total_seconds(),
                'url': service_url
            }
        except Exception as e:
            status_results[service_name] = {
                'status': 'error',
                'error': str(e),
                'url': service_url
            }
    
    return jsonify({
        'services': status_results,
        'overall_health': 'healthy' if all(s.get('status') == 'healthy' for s in status_results.values()) else 'degraded'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5013)
