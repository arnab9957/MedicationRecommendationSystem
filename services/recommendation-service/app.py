from flask import Flask, request, jsonify
import pandas as pd
import os

app = Flask(__name__)

# Load recommendation data
try:
    description = pd.read_csv('/app/data/description.csv')
    medications = pd.read_csv('/app/data/medications.csv')
    precautions = pd.read_csv('/app/data/precautions_df.csv')
    diets = pd.read_csv('/app/data/diets.csv')
    workout = pd.read_csv('/app/data/workout_df.csv')
except Exception as e:
    print(f"Data loading error: {e}")
    description = medications = precautions = diets = workout = pd.DataFrame()

@app.route('/health')
def health():
    return jsonify({'status': 'healthy'})

@app.route('/recommendations/<disease>')
def get_recommendations(disease):
    try:
        result = {
            'disease': disease,
            'description': '',
            'medications': [],
            'precautions': [],
            'diet': [],
            'workout': []
        }
        
        # Get description
        if not description.empty:
            desc_series = description[description['Disease'] == disease]['Description']
            result['description'] = " ".join([str(w) for w in desc_series])
        
        # Get medications
        if not medications.empty:
            med_series = medications[medications['Disease'] == disease]['Medication']
            result['medications'] = [m for m in med_series.values]
        
        # Get precautions
        if not precautions.empty:
            pre_df = precautions[precautions['Disease'] == disease]
            if not pre_df.empty:
                precaution_cols = ['Precaution_1', 'Precaution_2', 'Precaution_3', 'Precaution_4']
                result['precautions'] = [col for col in pre_df[precaution_cols].values[0] if pd.notna(col)]
        
        # Get diet recommendations
        if not diets.empty:
            diet_series = diets[diets['Disease'] == disease]['Diet']
            result['diet'] = [d for d in diet_series.values]
        
        # Get workout recommendations
        if not workout.empty:
            workout_series = workout[workout['disease'] == disease]['workout']
            result['workout'] = [w for w in workout_series.values]
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': 'Failed to get recommendations'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003)
