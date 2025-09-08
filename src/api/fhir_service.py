from flask import Flask, request, jsonify
import requests
import json
from datetime import datetime
from typing import Dict, List, Optional
import uuid

app = Flask(__name__)

class FHIRService:
    def __init__(self, base_url: str = "https://hapi.fhir.org/baseR4"):
        self.base_url = base_url
        self.headers = {
            'Content-Type': 'application/fhir+json',
            'Accept': 'application/fhir+json'
        }
    
    def create_patient(self, patient_data: Dict) -> Dict:
        """Create FHIR Patient resource"""
        fhir_patient = {
            "resourceType": "Patient",
            "id": str(uuid.uuid4()),
            "identifier": [{
                "system": "http://medicare-ai.com/patient-id",
                "value": patient_data.get('patient_id')
            }],
            "name": [{
                "family": patient_data.get('last_name', ''),
                "given": [patient_data.get('first_name', '')]
            }],
            "gender": patient_data.get('gender', 'unknown'),
            "birthDate": patient_data.get('birth_date'),
            "telecom": [{
                "system": "email",
                "value": patient_data.get('email')
            }] if patient_data.get('email') else []
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/Patient",
                headers=self.headers,
                json=fhir_patient,
                timeout=30
            )
            return response.json() if response.status_code == 201 else None
        except Exception as e:
            return {'error': str(e)}
    
    def create_observation(self, patient_id: str, symptoms: List[str], prediction: Dict) -> Dict:
        """Create FHIR Observation for symptom assessment"""
        observation = {
            "resourceType": "Observation",
            "id": str(uuid.uuid4()),
            "status": "final",
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                    "code": "survey",
                    "display": "Survey"
                }]
            }],
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "72133-2",
                    "display": "Health assessment"
                }]
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": datetime.now().isoformat(),
            "valueString": prediction.get('prediction'),
            "component": [
                {
                    "code": {
                        "coding": [{
                            "system": "http://medicare-ai.com/codes",
                            "code": "confidence",
                            "display": "Confidence Score"
                        }]
                    },
                    "valueQuantity": {
                        "value": prediction.get('confidence_score', 0),
                        "unit": "percent"
                    }
                },
                {
                    "code": {
                        "coding": [{
                            "system": "http://medicare-ai.com/codes",
                            "code": "symptoms",
                            "display": "Reported Symptoms"
                        }]
                    },
                    "valueString": ", ".join(symptoms)
                }
            ]
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/Observation",
                headers=self.headers,
                json=observation,
                timeout=30
            )
            return response.json() if response.status_code == 201 else None
        except Exception as e:
            return {'error': str(e)}
    
    def create_medication_request(self, patient_id: str, medications: List[str]) -> List[Dict]:
        """Create FHIR MedicationRequest resources"""
        requests_created = []
        
        for medication in medications:
            med_request = {
                "resourceType": "MedicationRequest",
                "id": str(uuid.uuid4()),
                "status": "draft",
                "intent": "proposal",
                "medicationCodeableConcept": {
                    "text": medication
                },
                "subject": {
                    "reference": f"Patient/{patient_id}"
                },
                "authoredOn": datetime.now().isoformat(),
                "requester": {
                    "reference": "Organization/medicare-ai"
                },
                "dosageInstruction": [{
                    "text": "As directed by healthcare provider"
                }]
            }
            
            try:
                response = requests.post(
                    f"{self.base_url}/MedicationRequest",
                    headers=self.headers,
                    json=med_request,
                    timeout=30
                )
                if response.status_code == 201:
                    requests_created.append(response.json())
            except Exception as e:
                requests_created.append({'error': str(e)})
        
        return requests_created
    
    def get_patient_observations(self, patient_id: str) -> List[Dict]:
        """Get patient's observations from FHIR server"""
        try:
            response = requests.get(
                f"{self.base_url}/Observation?subject=Patient/{patient_id}",
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                bundle = response.json()
                return bundle.get('entry', [])
            return []
        except Exception as e:
            return [{'error': str(e)}]

fhir_service = FHIRService()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'fhir_integration'})

@app.route('/fhir/patient', methods=['POST'])
def create_fhir_patient():
    data = request.get_json()
    result = fhir_service.create_patient(data)
    return jsonify(result)

@app.route('/fhir/observation', methods=['POST'])
def create_fhir_observation():
    data = request.get_json()
    patient_id = data.get('patient_id')
    symptoms = data.get('symptoms', [])
    prediction = data.get('prediction', {})
    
    result = fhir_service.create_observation(patient_id, symptoms, prediction)
    return jsonify(result)

@app.route('/fhir/medication-request', methods=['POST'])
def create_fhir_medication_request():
    data = request.get_json()
    patient_id = data.get('patient_id')
    medications = data.get('medications', [])
    
    results = fhir_service.create_medication_request(patient_id, medications)
    return jsonify(results)

@app.route('/fhir/patient/<patient_id>/observations')
def get_patient_fhir_observations(patient_id):
    observations = fhir_service.get_patient_observations(patient_id)
    return jsonify(observations)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5007)
