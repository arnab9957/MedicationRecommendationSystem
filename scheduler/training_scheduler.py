import schedule
import time
import requests
import logging
from datetime import datetime
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/app/logs/scheduler.log'),
        logging.StreamHandler()
    ]
)

MONITORING_SERVICE_URL = os.getenv('MONITORING_SERVICE_URL', 'http://monitoring-service:5004')

def check_and_trigger_training():
    """Check if training should be triggered"""
    try:
        logging.info("Checking if model retraining is needed...")
        
        # Call monitoring service to check training schedule
        response = requests.get(f"{MONITORING_SERVICE_URL}/training/schedule", timeout=60)
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('training_triggered'):
                logging.info(f"Training triggered: {result.get('reason')}")
                logging.info(f"New accuracy: {result.get('new_accuracy')}")
            else:
                logging.info(f"No training needed: {result.get('reason')}")
        else:
            logging.error(f"Failed to check training schedule: {response.status_code}")
    
    except Exception as e:
        logging.error(f"Error in training check: {e}")

def check_model_health():
    """Check model performance and alerts"""
    try:
        logging.info("Checking model health...")
        
        # Get current alerts
        response = requests.get(f"{MONITORING_SERVICE_URL}/alerts/status", timeout=30)
        
        if response.status_code == 200:
            alerts = response.json()
            
            if alerts.get('alert_count', 0) > 0:
                logging.warning(f"Found {alerts['alert_count']} alerts:")
                for alert in alerts.get('alerts', []):
                    logging.warning(f"  {alert['type']}: {alert['message']}")
            else:
                logging.info("No alerts found - model health OK")
        else:
            logging.error(f"Failed to check alerts: {response.status_code}")
    
    except Exception as e:
        logging.error(f"Error checking model health: {e}")

def main():
    """Main scheduler loop"""
    logging.info("Starting MLOps scheduler...")
    
    # Schedule training checks
    schedule.every(6).hours.do(check_and_trigger_training)  # Every 6 hours
    schedule.every().day.at("02:00").do(check_and_trigger_training)  # Daily at 2 AM
    
    # Schedule health checks
    schedule.every(30).minutes.do(check_model_health)  # Every 30 minutes
    
    logging.info("Scheduler configured. Running...")
    
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logging.info("Scheduler stopped by user")
            break
        except Exception as e:
            logging.error(f"Scheduler error: {e}")
            time.sleep(300)  # Wait 5 minutes on error

if __name__ == "__main__":
    main()
