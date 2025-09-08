from flask import Flask, request, jsonify
import json
from datetime import datetime, timedelta
import redis
from typing import Dict, List
import requests
import os

app = Flask(__name__)
redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)

class PushNotificationService:
    def __init__(self):
        self.vapid_private_key = os.getenv('VAPID_PRIVATE_KEY')
        self.vapid_public_key = os.getenv('VAPID_PUBLIC_KEY')
        self.vapid_email = os.getenv('VAPID_EMAIL', 'admin@medicare-ai.com')
    
    def subscribe_user(self, user_id: str, subscription_data: Dict, consent: bool = True) -> bool:
        """Subscribe user for push notifications with consent"""
        if not consent:
            return False
        
        subscription = {
            'user_id': user_id,
            'endpoint': subscription_data.get('endpoint'),
            'keys': subscription_data.get('keys', {}),
            'subscribed_at': datetime.now().isoformat(),
            'consent_given': consent,
            'notification_types': subscription_data.get('types', ['health_reminders', 'medication_alerts'])
        }
        
        # Store subscription
        key = f"push_subscription:{user_id}"
        redis_client.set(key, json.dumps(subscription), ex=86400 * 365)  # 1 year
        
        return True
    
    def unsubscribe_user(self, user_id: str) -> bool:
        """Unsubscribe user from push notifications"""
        key = f"push_subscription:{user_id}"
        return redis_client.delete(key) > 0
    
    def schedule_health_reminder(self, user_id: str, reminder_data: Dict) -> str:
        """Schedule health reminder notification"""
        reminder_id = f"reminder_{user_id}_{int(datetime.now().timestamp())}"
        
        reminder = {
            'id': reminder_id,
            'user_id': user_id,
            'type': 'health_reminder',
            'title': reminder_data.get('title', 'Health Reminder'),
            'message': reminder_data.get('message'),
            'scheduled_time': reminder_data.get('scheduled_time'),
            'recurring': reminder_data.get('recurring', False),
            'interval_hours': reminder_data.get('interval_hours', 24),
            'created_at': datetime.now().isoformat()
        }
        
        # Store reminder
        key = f"scheduled_reminder:{reminder_id}"
        redis_client.set(key, json.dumps(reminder), ex=86400 * 30)  # 30 days
        
        # Add to user's reminders list
        user_reminders_key = f"user_reminders:{user_id}"
        redis_client.lpush(user_reminders_key, reminder_id)
        redis_client.expire(user_reminders_key, 86400 * 30)
        
        return reminder_id
    
    def send_immediate_notification(self, user_id: str, notification: Dict) -> bool:
        """Send immediate push notification"""
        subscription = self.get_user_subscription(user_id)
        if not subscription or not subscription.get('consent_given'):
            return False
        
        payload = {
            'title': notification.get('title', 'MediCare AI'),
            'body': notification.get('message'),
            'icon': '/static/icon-192x192.png',
            'badge': '/static/badge-72x72.png',
            'data': {
                'type': notification.get('type', 'general'),
                'timestamp': datetime.now().isoformat(),
                'url': notification.get('url', '/')
            }
        }
        
        return self._send_push_notification(subscription, payload)
    
    def get_user_subscription(self, user_id: str) -> Dict:
        """Get user's push subscription"""
        key = f"push_subscription:{user_id}"
        subscription_data = redis_client.get(key)
        return json.loads(subscription_data) if subscription_data else None
    
    def process_scheduled_reminders(self):
        """Process and send scheduled reminders"""
        current_time = datetime.now()
        
        # Get all scheduled reminders
        reminder_keys = redis_client.keys("scheduled_reminder:*")
        
        for key in reminder_keys:
            reminder_data = redis_client.get(key)
            if not reminder_data:
                continue
            
            reminder = json.loads(reminder_data)
            scheduled_time = datetime.fromisoformat(reminder['scheduled_time'])
            
            # Check if it's time to send
            if current_time >= scheduled_time:
                notification = {
                    'title': reminder['title'],
                    'message': reminder['message'],
                    'type': reminder['type']
                }
                
                success = self.send_immediate_notification(reminder['user_id'], notification)
                
                if success:
                    # Handle recurring reminders
                    if reminder['recurring']:
                        next_time = scheduled_time + timedelta(hours=reminder['interval_hours'])
                        reminder['scheduled_time'] = next_time.isoformat()
                        redis_client.set(key, json.dumps(reminder), ex=86400 * 30)
                    else:
                        # Remove one-time reminder
                        redis_client.delete(key)
    
    def _send_push_notification(self, subscription: Dict, payload: Dict) -> bool:
        """Send push notification using web push protocol"""
        try:
            # In a real implementation, use pywebpush library
            # This is a simplified version
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'key={self.vapid_private_key}',
                'TTL': '86400'
            }
            
            data = {
                'registration_ids': [subscription['endpoint']],
                'data': payload
            }
            
            # Mock successful send for demo
            return True
            
        except Exception as e:
            print(f"Failed to send push notification: {e}")
            return False

notification_service = PushNotificationService()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'push_notifications'})

@app.route('/notifications/subscribe', methods=['POST'])
def subscribe():
    data = request.get_json()
    user_id = data.get('user_id')
    subscription_data = data.get('subscription')
    consent = data.get('consent', False)
    
    if not user_id or not subscription_data or not consent:
        return jsonify({'error': 'User ID, subscription data, and consent required'}), 400
    
    success = notification_service.subscribe_user(user_id, subscription_data, consent)
    return jsonify({'success': success})

@app.route('/notifications/unsubscribe', methods=['POST'])
def unsubscribe():
    data = request.get_json()
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'User ID required'}), 400
    
    success = notification_service.unsubscribe_user(user_id)
    return jsonify({'success': success})

@app.route('/notifications/schedule', methods=['POST'])
def schedule_reminder():
    data = request.get_json()
    user_id = data.get('user_id')
    reminder_data = data.get('reminder')
    
    if not user_id or not reminder_data:
        return jsonify({'error': 'User ID and reminder data required'}), 400
    
    reminder_id = notification_service.schedule_health_reminder(user_id, reminder_data)
    return jsonify({'reminder_id': reminder_id})

@app.route('/notifications/send', methods=['POST'])
def send_notification():
    data = request.get_json()
    user_id = data.get('user_id')
    notification = data.get('notification')
    
    if not user_id or not notification:
        return jsonify({'error': 'User ID and notification data required'}), 400
    
    success = notification_service.send_immediate_notification(user_id, notification)
    return jsonify({'success': success})

@app.route('/notifications/process-scheduled')
def process_scheduled():
    """Endpoint to process scheduled reminders (called by cron)"""
    notification_service.process_scheduled_reminders()
    return jsonify({'status': 'processed'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5006)
