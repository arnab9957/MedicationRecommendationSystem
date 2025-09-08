from flask import Flask, request, render_template, jsonify, g, redirect, url_for
import numpy as np
import pandas as pd
import pickle
from config.secure_config import SecureConfigManager
from auth.oauth_provider import OAuth2Provider
from auth.jwt_auth import require_auth, UserRole
from auth.mfa import MFAManager
from validation.symptom_validator import SymptomValidationPipeline
from error_handling.error_handler import secure_endpoint, SecureErrorHandler, ErrorType
from security.validators import security_headers
from audit.logger import HIPAAAuditLogger, AuditEvent

# Initialize Flask app with secure configuration
config_manager = SecureConfigManager()
app_config = config_manager.load_config()

app = Flask(__name__)
app.config.update(app_config)

# Initialize components
oauth_provider = OAuth2Provider(app)
mfa_manager = MFAManager()
audit_logger = HIPAAAuditLogger()
error_handler = SecureErrorHandler()

# Load ML components
try:
    sym_des = pd.read_csv("data/symtoms_df.csv")
    precautions = pd.read_csv("data/precautions_df.csv")
    workout = pd.read_csv("data/workout_df.csv")
    description = pd.read_csv("data/description.csv")
    medications = pd.read_csv('data/medications.csv')
    diets = pd.read_csv("data/diets.csv")
    svc = pickle.load(open('models/svc.pkl','rb'))
except Exception as e:
    audit_logger.log_event(AuditEvent.DATA_ACCESS, details={'startup_error': str(e)})

symptoms_dict = {'itching': 0, 'skin_rash': 1, 'continuous_sneezing': 3, 'joint_pain': 6, 'stomach_pain': 7, 'fatigue': 14, 'headache': 31, 'cough': 24, 'high_fever': 25, 'nausea': 34, 'vomiting': 11, 'dizziness': 64, 'chest_pain': 56, 'back_pain': 37}  # Truncated for brevity
diseases_list = {15: 'Fungal infection', 4: 'Allergy', 16: 'GERD', 12: 'Diabetes', 23: 'Hypertension', 30: 'Migraine'}  # Truncated for brevity

# Initialize validation pipeline
validator = SymptomValidationPipeline(symptoms_dict)

def helper(dis):
    desc, pre, med, die, wrkout = "", [], [], [], []
    try:
        if not description.empty:
            desc_series = description[description['Disease'] == dis]['Description']
            desc = " ".join([str(w) for w in desc_series])
        if not precautions.empty:
            pre_df = precautions[precautions['Disease'] == dis][['Precaution_1', 'Precaution_2', 'Precaution_3', 'Precaution_4']]
            pre = [col for col in pre_df.values]
        if not medications.empty:
            med_series = medications[medications['Disease'] == dis]['Medication']
            med = [m for m in med_series.values]
    except Exception as e:
        audit_logger.log_event(AuditEvent.DATA_ACCESS, details={'helper_error': str(e)})
    return desc, pre, med, die, wrkout

def get_predicted_value(patient_symptoms):
    input_vector = np.zeros(len(symptoms_dict))
    for item in patient_symptoms:
        if item in symptoms_dict:
            input_vector[symptoms_dict[item]] = 1
    try:
        pred = svc.predict([input_vector])[0]
        return diseases_list.get(pred, "Unknown Disease")
    except Exception as e:
        raise ValueError(f"Prediction failed: {str(e)}")

# Routes
@app.route("/")
@security_headers
def index():
    return render_template("index.html")

@app.route('/auth/login')
@security_headers
def login():
    return oauth_provider.login()

@app.route('/auth/callback')
@security_headers
def oauth_callback():
    return oauth_provider.callback()

@app.route('/auth/mfa/setup', methods=['POST'])
@security_headers
@require_auth()
@secure_endpoint
def setup_mfa():
    user_email = request.json.get('email')
    if not user_email:
        raise ValueError("Email required for MFA setup")
    
    secret, totp_uri = mfa_manager.generate_secret(user_email)
    qr_code = mfa_manager.generate_qr_code(totp_uri)
    
    audit_logger.log_event(AuditEvent.DATA_ACCESS, request.user['user_id'], 
                          {'action': 'mfa_setup'})
    
    return jsonify({'secret': secret, 'qr_code': qr_code})

@app.route('/auth/mfa/verify', methods=['POST'])
@security_headers
@require_auth()
@secure_endpoint
def verify_mfa():
    secret = request.json.get('secret')
    token = request.json.get('token')
    
    if not secret or not token:
        raise ValueError("Secret and token required")
    
    if mfa_manager.verify_token(secret, token):
        audit_logger.log_event(AuditEvent.LOGIN, request.user['user_id'], 
                              {'mfa_verified': True})
        return jsonify({'verified': True})
    else:
        audit_logger.log_event(AuditEvent.FAILED_AUTH, request.user['user_id'], 
                              {'reason': 'invalid_mfa_token'})
        raise ValueError("Invalid MFA token")

@app.route('/predict', methods=['POST'])
@security_headers
@require_auth(UserRole.PATIENT)
@secure_endpoint
def predict():
    symptoms_input = request.json.get('symptoms')
    
    if not symptoms_input:
        raise ValueError("Symptoms input required")
    
    # Enhanced validation pipeline
    is_valid, valid_symptoms, error_msg = validator.validate_symptoms(symptoms_input)
    
    if not is_valid:
        raise ValueError(error_msg)
    
    # Log PHI access
    audit_logger.log_phi_access(request.user['user_id'], 'symptom_analysis', len(valid_symptoms))
    
    predicted_disease = get_predicted_value(valid_symptoms)
    dis_des, precautions_list, medications_list, rec_diet, workout_list = helper(predicted_disease)
    
    audit_logger.log_event(AuditEvent.PREDICTION_REQUEST, request.user['user_id'], 
                          {'predicted_disease': predicted_disease, 'symptom_count': len(valid_symptoms)})
    
    return jsonify({
        'predicted_disease': predicted_disease,
        'description': dis_des,
        'precautions': precautions_list[0] if precautions_list else [],
        'medications': medications_list,
        'diet': rec_diet,
        'workout': workout_list
    })

@app.errorhandler(404)
def not_found(error):
    return error_handler.handle_error(ErrorType.SYSTEM_ERROR, "Resource not found")

@app.errorhandler(500)
def internal_error(error):
    return error_handler.handle_error(ErrorType.SYSTEM_ERROR, "Internal server error")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, ssl_context='adhoc')
