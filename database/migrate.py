import pandas as pd
import json
from sqlalchemy import create_engine
from database.models import Base, Disease, Symptom, DiseaseSymptom, Medication, Precaution, Diet, Workout, get_session
import os

def migrate_csv_to_db():
    # Create tables
    engine = create_engine(os.getenv('DATABASE_URL'))
    Base.metadata.create_all(engine)
    
    session = get_session()
    
    try:
        # Load CSV files
        symptoms_df = pd.read_csv('data/symtoms_df.csv')
        medications_df = pd.read_csv('data/medications.csv')
        description_df = pd.read_csv('data/description.csv')
        precautions_df = pd.read_csv('data/precautions_df.csv')
        diets_df = pd.read_csv('data/diets.csv')
        workout_df = pd.read_csv('data/workout_df.csv')
        
        # Migrate diseases
        diseases = {}
        for _, row in description_df.iterrows():
            disease = Disease(name=row['Disease'], description=row['Description'])
            session.add(disease)
            session.flush()
            diseases[row['Disease']] = disease.id
        
        # Migrate symptoms
        symptoms = {}
        symptom_names = set()
        for _, row in symptoms_df.iterrows():
            for col in ['Symptom_1', 'Symptom_2', 'Symptom_3', 'Symptom_4']:
                if pd.notna(row[col]):
                    symptom_name = row[col].strip()
                    if symptom_name and symptom_name not in symptom_names:
                        symptom = Symptom(name=symptom_name)
                        session.add(symptom)
                        session.flush()
                        symptoms[symptom_name] = symptom.id
                        symptom_names.add(symptom_name)
        
        # Migrate disease-symptom relationships
        for _, row in symptoms_df.iterrows():
            disease_id = diseases.get(row['Disease'])
            if disease_id:
                for col in ['Symptom_1', 'Symptom_2', 'Symptom_3', 'Symptom_4']:
                    if pd.notna(row[col]):
                        symptom_name = row[col].strip()
                        symptom_id = symptoms.get(symptom_name)
                        if symptom_id:
                            ds = DiseaseSymptom(disease_id=disease_id, symptom_id=symptom_id)
                            session.add(ds)
        
        # Migrate medications
        for _, row in medications_df.iterrows():
            disease_id = diseases.get(row['Disease'])
            if disease_id:
                med_list = json.loads(row['Medication'].replace("'", '"'))
                for med_name in med_list:
                    medication = Medication(disease_id=disease_id, name=med_name)
                    session.add(medication)
        
        # Migrate precautions
        for _, row in precautions_df.iterrows():
            disease_id = diseases.get(row['Disease'])
            if disease_id:
                for i, col in enumerate(['Precaution_1', 'Precaution_2', 'Precaution_3', 'Precaution_4'], 1):
                    if pd.notna(row[col]):
                        precaution = Precaution(disease_id=disease_id, description=row[col], priority=i)
                        session.add(precaution)
        
        # Migrate diets
        for _, row in diets_df.iterrows():
            disease_id = diseases.get(row['Disease'])
            if disease_id:
                diet = Diet(disease_id=disease_id, recommendation=row['Diet'])
                session.add(diet)
        
        # Migrate workouts
        for _, row in workout_df.iterrows():
            disease_id = diseases.get(row['disease'])
            if disease_id:
                workout = Workout(disease_id=disease_id, exercise=row['workout'])
                session.add(workout)
        
        session.commit()
        print("Migration completed successfully!")
        
    except Exception as e:
        session.rollback()
        print(f"Migration failed: {e}")
    finally:
        session.close()

if __name__ == '__main__':
    migrate_csv_to_db()
