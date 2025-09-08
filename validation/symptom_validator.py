import re
import pandas as pd
from typing import List, Tuple, Dict
from audit.logger import HIPAAAuditLogger, AuditEvent
from flask import g

class SymptomValidationPipeline:
    def __init__(self, symptoms_dict: Dict[str, int]):
        self.symptoms_dict = symptoms_dict
        self.audit_logger = HIPAAAuditLogger()
        self.max_symptoms = 10
        self.max_input_length = 500
    
    def validate_symptoms(self, symptoms_input: str) -> Tuple[bool, List[str], str]:
        """
        Comprehensive symptom validation pipeline
        Returns: (is_valid, validated_symptoms, error_message)
        """
        user_id = getattr(g, 'user_id', 'anonymous')
        
        # Log validation attempt
        self.audit_logger.log_event(
            AuditEvent.DATA_ACCESS, 
            user_id,
            {'action': 'symptom_validation', 'input_length': len(symptoms_input)}
        )
        
        # Step 1: Basic input sanitization
        if not self._basic_validation(symptoms_input):
            return False, [], "Invalid input format or length"
        
        # Step 2: Sanitize and parse
        sanitized_input = self._sanitize_input(symptoms_input)
        symptom_list = self._parse_symptoms(sanitized_input)
        
        # Step 3: Validate against known symptoms
        valid_symptoms, invalid_symptoms = self._validate_against_database(symptom_list)
        
        # Step 4: Check limits
        if len(valid_symptoms) == 0:
            return False, [], "No valid symptoms found"
        
        if len(valid_symptoms) > self.max_symptoms:
            return False, [], f"Too many symptoms (max {self.max_symptoms})"
        
        if invalid_symptoms:
            error_msg = f"Unknown symptoms: {', '.join(invalid_symptoms)}"
            return False, [], error_msg
        
        # Log successful validation
        self.audit_logger.log_event(
            AuditEvent.DATA_ACCESS,
            user_id,
            {'action': 'symptom_validation_success', 'symptom_count': len(valid_symptoms)}
        )
        
        return True, valid_symptoms, ""
    
    def _basic_validation(self, input_str: str) -> bool:
        if not input_str or len(input_str.strip()) == 0:
            return False
        if len(input_str) > self.max_input_length:
            return False
        # Allow only letters, spaces, commas, underscores, parentheses
        pattern = r'^[a-zA-Z\s,_()]+$'
        return bool(re.match(pattern, input_str))
    
    def _sanitize_input(self, input_str: str) -> str:
        # Remove potential XSS/injection characters
        sanitized = re.sub(r'[<>"\';\\]', '', input_str)
        # Normalize whitespace
        sanitized = re.sub(r'\s+', ' ', sanitized)
        return sanitized.strip().lower()
    
    def _parse_symptoms(self, sanitized_input: str) -> List[str]:
        # Split by comma and clean each symptom
        symptoms = [s.strip() for s in sanitized_input.split(',')]
        # Remove empty strings and duplicates
        return list(set(filter(None, symptoms)))
    
    def _validate_against_database(self, symptom_list: List[str]) -> Tuple[List[str], List[str]]:
        valid_symptoms = []
        invalid_symptoms = []
        
        for symptom in symptom_list:
            # Direct match
            if symptom in self.symptoms_dict:
                valid_symptoms.append(symptom)
            # Try with underscores instead of spaces
            elif symptom.replace(' ', '_') in self.symptoms_dict:
                valid_symptoms.append(symptom.replace(' ', '_'))
            else:
                invalid_symptoms.append(symptom)
        
        return valid_symptoms, invalid_symptoms
