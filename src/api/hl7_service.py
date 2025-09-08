from flask import Flask, request, jsonify
from datetime import datetime
import re
from typing import Dict, List, Optional

app = Flask(__name__)

class HL7MessageProcessor:
    def __init__(self):
        self.field_separator = '|'
        self.component_separator = '^'
        self.repetition_separator = '~'
        self.escape_character = '\\'
        self.subcomponent_separator = '&'
    
    def parse_hl7_message(self, message: str) -> Dict:
        """Parse HL7 message into structured format"""
        lines = message.strip().split('\n')
        parsed_message = {
            'message_type': '',
            'segments': {},
            'raw_message': message
        }
        
        for line in lines:
            if not line.strip():
                continue
            
            segment = self.parse_segment(line)
            segment_type = segment['segment_type']
            
            if segment_type == 'MSH':
                parsed_message['message_type'] = segment['fields'].get('9', '')
            
            if segment_type not in parsed_message['segments']:
                parsed_message['segments'][segment_type] = []
            
            parsed_message['segments'][segment_type].append(segment)
        
        return parsed_message
    
    def parse_segment(self, segment_line: str) -> Dict:
        """Parse individual HL7 segment"""
        fields = segment_line.split(self.field_separator)
        segment_type = fields[0]
        
        parsed_segment = {
            'segment_type': segment_type,
            'fields': {}
        }
        
        for i, field in enumerate(fields[1:], 1):
            parsed_segment['fields'][str(i)] = field
        
        return parsed_segment
    
    def create_ack_message(self, original_message: Dict, status: str = 'AA') -> str:
        """Create HL7 ACK message"""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        
        msh_segment = f"MSH|^~\\&|MEDICARE_AI|MEDICARE_AI|SENDER|SENDER|{timestamp}||ACK|{timestamp}|P|2.5"
        msa_segment = f"MSA|{status}|{timestamp}|Message accepted"
        
        return f"{msh_segment}\n{msa_segment}"
    
    def extract_patient_data(self, message: Dict) -> Dict:
        """Extract patient data from HL7 message"""
        patient_data = {}
        
        # Extract from PID segment
        pid_segments = message['segments'].get('PID', [])
        if pid_segments:
            pid = pid_segments[0]['fields']
            patient_data.update({
                'patient_id': pid.get('3', ''),
                'name': pid.get('5', ''),
                'birth_date': pid.get('7', ''),
                'gender': pid.get('8', ''),
                'address': pid.get('11', '')
            })
        
        # Extract from OBX segments (observations)
        obx_segments = message['segments'].get('OBX', [])
        observations = []
        for obx in obx_segments:
            fields = obx['fields']
            observations.append({
                'observation_id': fields.get('3', ''),
                'value': fields.get('5', ''),
                'units': fields.get('6', ''),
                'reference_range': fields.get('7', '')
            })
        
        patient_data['observations'] = observations
        return patient_data
    
    def create_oru_message(self, patient_data: Dict, results: Dict) -> str:
        """Create HL7 ORU (Observation Result) message"""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        
        # MSH segment
        msh = f"MSH|^~\\&|MEDICARE_AI|MEDICARE_AI|EHR|EHR|{timestamp}||ORU^R01|{timestamp}|P|2.5"
        
        # PID segment
        pid = f"PID|1||{patient_data.get('patient_id', '')}||{patient_data.get('name', '')}||{patient_data.get('birth_date', '')}|{patient_data.get('gender', '')}"
        
        # OBR segment (observation request)
        obr = f"OBR|1||{timestamp}|AI_ASSESSMENT^AI Health Assessment^LOCAL|||{timestamp}"
        
        # OBX segments (observation results)
        obx_segments = []
        obx_segments.append(f"OBX|1|ST|PREDICTION^Predicted Condition^LOCAL||{results.get('prediction', '')}|||N|||F")
        obx_segments.append(f"OBX|2|NM|CONFIDENCE^Confidence Score^LOCAL||{results.get('confidence_score', 0)}|%||N|||F")
        
        if results.get('medications'):
            for i, med in enumerate(results['medications'], 3):
                obx_segments.append(f"OBX|{i}|ST|MEDICATION^Recommended Medication^LOCAL||{med}|||N|||F")
        
        return '\n'.join([msh, pid, obr] + obx_segments)

hl7_processor = HL7MessageProcessor()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'hl7_integration'})

@app.route('/hl7/receive', methods=['POST'])
def receive_hl7_message():
    """Receive and process HL7 message"""
    content_type = request.headers.get('Content-Type', '')
    
    if 'application/hl7-v2' in content_type:
        message_data = request.data.decode('utf-8')
    else:
        data = request.get_json()
        message_data = data.get('message', '')
    
    try:
        parsed_message = hl7_processor.parse_hl7_message(message_data)
        patient_data = hl7_processor.extract_patient_data(parsed_message)
        
        # Create ACK message
        ack_message = hl7_processor.create_ack_message(parsed_message)
        
        return jsonify({
            'status': 'success',
            'patient_data': patient_data,
            'ack_message': ack_message,
            'parsed_segments': list(parsed_message['segments'].keys())
        })
    
    except Exception as e:
        error_ack = hl7_processor.create_ack_message({}, 'AE')
        return jsonify({
            'status': 'error',
            'error': str(e),
            'ack_message': error_ack
        }), 400

@app.route('/hl7/send-results', methods=['POST'])
def send_hl7_results():
    """Send assessment results as HL7 ORU message"""
    data = request.get_json()
    patient_data = data.get('patient_data', {})
    results = data.get('results', {})
    
    try:
        oru_message = hl7_processor.create_oru_message(patient_data, results)
        
        return jsonify({
            'status': 'success',
            'hl7_message': oru_message,
            'message_type': 'ORU^R01'
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 400

@app.route('/hl7/parse', methods=['POST'])
def parse_hl7():
    """Parse HL7 message for testing"""
    data = request.get_json()
    message = data.get('message', '')
    
    try:
        parsed = hl7_processor.parse_hl7_message(message)
        return jsonify(parsed)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5008)
