import os
import boto3
import json
from typing import Dict, Any
from dotenv import load_dotenv

class SecureConfigManager:
    def __init__(self):
        load_dotenv()
        self.required_configs = [
            'SECRET_KEY', 'GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET',
            'DATABASE_URL', 'ENCRYPTION_KEY'
        ]
        self.secrets_client = None
        
        # Initialize AWS Secrets Manager if credentials available
        if os.getenv('AWS_ACCESS_KEY_ID'):
            self.secrets_client = boto3.client('secretsmanager')
    
    def load_config(self) -> Dict[str, Any]:
        config = {}
        
        # Load from environment variables first
        for key in self.required_configs:
            config[key] = os.getenv(key)
        
        # Load from AWS Secrets Manager if available
        if self.secrets_client:
            secret_name = os.getenv('AWS_SECRET_NAME', 'medicare-ai/config')
            try:
                response = self.secrets_client.get_secret_value(SecretId=secret_name)
                secrets = json.loads(response['SecretString'])
                config.update(secrets)
            except Exception as e:
                print(f"Warning: Could not load from Secrets Manager: {e}")
        
        # Validate configuration
        self._validate_config(config)
        return config
    
    def _validate_config(self, config: Dict[str, Any]):
        missing = [key for key in self.required_configs if not config.get(key)]
        if missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")
        
        # Validate key lengths for security
        if len(config.get('SECRET_KEY', '')) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
        
        if len(config.get('ENCRYPTION_KEY', '')) < 32:
            raise ValueError("ENCRYPTION_KEY must be at least 32 characters")
    
    def get_database_config(self) -> Dict[str, str]:
        return {
            'url': os.getenv('DATABASE_URL', 'sqlite:///medicare.db'),
            'encryption_key': os.getenv('DATABASE_ENCRYPTION_KEY'),
            'ssl_mode': os.getenv('DATABASE_SSL_MODE', 'require')
        }
