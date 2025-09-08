from flask import Flask, request, jsonify
import requests
import json
import hmac
import hashlib
from datetime import datetime
from typing import Dict, List
import redis
import uuid

app = Flask(__name__)
redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)

class WebhookManager:
    def __init__(self):
        self.webhook_secret = "medicare_ai_webhook_secret_2024"
        self.registered_webhooks = {}
    
    def register_webhook(self, endpoint_url: str, events: List[str], secret: str = None) -> str:
        """Register a webhook endpoint"""
        webhook_id = str(uuid.uuid4())
        
        webhook_config = {
            'id': webhook_id,
            'url': endpoint_url,
            'events': events,
            'secret': secret or self.webhook_secret,
            'created_at': datetime.now().isoformat(),
            'active': True
        }
        
        # Store in Redis
        redis_client.set(f"webhook:{webhook_id}", json.dumps(webhook_config))
        
        # Add to events index
        for event in events:
            redis_client.sadd(f"webhooks_for_event:{event}", webhook_id)
        
        return webhook_id
    
    def verify_signature(self, payload: str, signature: str, secret: str) -> bool:
        """Verify webhook signature"""
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(f"sha256={expected_signature}", signature)
    
    def send_webhook(self, event_type: str, data: Dict) -> List[Dict]:
        """Send webhook to registered endpoints"""
        webhook_ids = redis_client.smembers(f"webhooks_for_event:{event_type}")
        results = []
        
        for webhook_id in webhook_ids:
            webhook_config_str = redis_client.get(f"webhook:{webhook_id}")
            if not webhook_config_str:
                continue
            
            webhook_config = json.loads(webhook_config_str)
            if not webhook_config.get('active'):
                continue
            
            payload = {
                'event': event_type,
                'timestamp': datetime.now().isoformat(),
                'data': data,
                'webhook_id': webhook_id
            }
            
            result = self._send_single_webhook(webhook_config, payload)
            results.append(result)
        
        return results
    
    def _send_single_webhook(self, webhook_config: Dict, payload: Dict) -> Dict:
        """Send webhook to single endpoint"""
        try:
            payload_str = json.dumps(payload)
            signature = hmac.new(
                webhook_config['secret'].encode('utf-8'),
                payload_str.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            headers = {
                'Content-Type': 'application/json',
                'X-Medicare-AI-Signature': f"sha256={signature}",
                'X-Medicare-AI-Event': payload['event'],
                'User-Agent': 'Medicare-AI-Webhook/1.0'
            }
            
            response = requests.post(
                webhook_config['url'],
                data=payload_str,
                headers=headers,
                timeout=30
            )
            
            return {
                'webhook_id': webhook_config['id'],
                'url': webhook_config['url'],
                'status_code': response.status_code,
                'success': 200 <= response.status_code < 300,
                'response_time': response.elapsed.total_seconds()
            }
        
        except Exception as e:
            return {
                'webhook_id': webhook_config['id'],
                'url': webhook_config['url'],
                'success': False,
                'error': str(e)
            }
    
    def get_webhook_logs(self, webhook_id: str, limit: int = 50) -> List[Dict]:
        """Get webhook delivery logs"""
        logs = redis_client.lrange(f"webhook_logs:{webhook_id}", 0, limit - 1)
        return [json.loads(log) for log in logs]
    
    def log_webhook_delivery(self, webhook_id: str, result: Dict):
        """Log webhook delivery result"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'webhook_id': webhook_id,
            **result
        }
        
        redis_client.lpush(f"webhook_logs:{webhook_id}", json.dumps(log_entry))
        redis_client.ltrim(f"webhook_logs:{webhook_id}", 0, 999)  # Keep last 1000 logs

webhook_manager = WebhookManager()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'webhook_integration'})

@app.route('/webhooks/register', methods=['POST'])
def register_webhook():
    """Register a new webhook endpoint"""
    data = request.get_json()
    
    endpoint_url = data.get('url')
    events = data.get('events', [])
    secret = data.get('secret')
    
    if not endpoint_url or not events:
        return jsonify({'error': 'URL and events are required'}), 400
    
    webhook_id = webhook_manager.register_webhook(endpoint_url, events, secret)
    
    return jsonify({
        'webhook_id': webhook_id,
        'status': 'registered',
        'events': events
    })

@app.route('/webhooks/<webhook_id>', methods=['DELETE'])
def unregister_webhook(webhook_id):
    """Unregister a webhook"""
    webhook_config_str = redis_client.get(f"webhook:{webhook_id}")
    if not webhook_config_str:
        return jsonify({'error': 'Webhook not found'}), 404
    
    webhook_config = json.loads(webhook_config_str)
    
    # Remove from events index
    for event in webhook_config['events']:
        redis_client.srem(f"webhooks_for_event:{event}", webhook_id)
    
    # Delete webhook config
    redis_client.delete(f"webhook:{webhook_id}")
    
    return jsonify({'status': 'unregistered'})

@app.route('/webhooks/receive', methods=['POST'])
def receive_webhook():
    """Receive webhook from external system"""
    signature = request.headers.get('X-Signature-256', '')
    payload = request.data.decode('utf-8')
    
    if not webhook_manager.verify_signature(payload, signature, webhook_manager.webhook_secret):
        return jsonify({'error': 'Invalid signature'}), 401
    
    try:
        data = json.loads(payload)
        event_type = data.get('event')
        
        # Process webhook data
        result = process_incoming_webhook(event_type, data)
        
        return jsonify({'status': 'processed', 'result': result})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/webhooks/send', methods=['POST'])
def send_webhook():
    """Send webhook to registered endpoints"""
    data = request.get_json()
    
    event_type = data.get('event')
    event_data = data.get('data', {})
    
    if not event_type:
        return jsonify({'error': 'Event type is required'}), 400
    
    results = webhook_manager.send_webhook(event_type, event_data)
    
    # Log results
    for result in results:
        webhook_manager.log_webhook_delivery(result['webhook_id'], result)
    
    return jsonify({
        'event': event_type,
        'webhooks_sent': len(results),
        'results': results
    })

@app.route('/webhooks/<webhook_id>/logs')
def get_webhook_logs(webhook_id):
    """Get webhook delivery logs"""
    limit = request.args.get('limit', 50, type=int)
    logs = webhook_manager.get_webhook_logs(webhook_id, limit)
    
    return jsonify({
        'webhook_id': webhook_id,
        'logs': logs
    })

def process_incoming_webhook(event_type: str, data: Dict) -> Dict:
    """Process incoming webhook data"""
    if event_type == 'patient.updated':
        # Update patient data in local system
        patient_id = data.get('patient_id')
        # Process patient update
        return {'action': 'patient_updated', 'patient_id': patient_id}
    
    elif event_type == 'lab.result':
        # Process lab results
        patient_id = data.get('patient_id')
        results = data.get('results', {})
        # Process lab results
        return {'action': 'lab_result_processed', 'patient_id': patient_id}
    
    elif event_type == 'appointment.scheduled':
        # Process appointment scheduling
        patient_id = data.get('patient_id')
        appointment_time = data.get('appointment_time')
        # Process appointment
        return {'action': 'appointment_processed', 'patient_id': patient_id}
    
    return {'action': 'processed', 'event_type': event_type}

# Event triggers for outgoing webhooks
def trigger_prediction_webhook(patient_id: str, prediction_data: Dict):
    """Trigger webhook when prediction is made"""
    webhook_manager.send_webhook('prediction.completed', {
        'patient_id': patient_id,
        'prediction': prediction_data['prediction'],
        'confidence': prediction_data['confidence_score'],
        'timestamp': datetime.now().isoformat()
    })

def trigger_patient_webhook(patient_id: str, action: str, data: Dict):
    """Trigger webhook for patient events"""
    webhook_manager.send_webhook(f'patient.{action}', {
        'patient_id': patient_id,
        'action': action,
        'data': data,
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5009)
