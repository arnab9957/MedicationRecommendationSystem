import redis
import json
from typing import List, Dict, Optional
from sqlalchemy.orm import sessionmaker
from database.models import Disease, Symptom, DiseaseSymptom, Medication, Precaution, Diet, Workout, PredictionLog, get_session
import os

class DatabaseService:
    def __init__(self):
        self.redis_client = None
        try:
            redis_host = os.getenv('REDIS_HOST', 'localhost')
            self.redis_client = redis.Redis(host=redis_host, port=6379, decode_responses=True)
            self.redis_client.ping()
        except:
            print("Redis not available, caching disabled")
    
    def _get_cache_key(self, prefix: str, identifier: str) -> str:
        return f"medicare:{prefix}:{identifier}"
    
    def _get_from_cache(self, key: str) -> Optional[Dict]:
        if not self.redis_client:
            return None
        try:
            data = self.redis_client.get(key)
            return json.loads(data) if data else None
        except:
            return None
    
    def _set_cache(self, key: str, data: Dict, ttl: int = 3600):
        if not self.redis_client:
            return
        try:
            self.redis_client.setex(key, ttl, json.dumps(data))
        except:
            pass
    
    def get_symptom_mapping(self) -> Dict[str, int]:
        cache_key = self._get_cache_key("symptoms", "mapping")
        cached = self._get_from_cache(cache_key)
        
        if cached:
            return cached
        
        session = get_session()
        try:
            symptoms = session.query(Symptom).all()
            mapping = {symptom.name: symptom.id for symptom in symptoms}
            self._set_cache(cache_key, mapping, ttl=86400)  # 24 hours
            return mapping
        finally:
            session.close()
    
    def get_disease_by_name(self, disease_name: str) -> Optional[Dict]:
        cache_key = self._get_cache_key("disease", disease_name)
        cached = self._get_from_cache(cache_key)
        
        if cached:
            return cached
        
        session = get_session()
        try:
            disease = session.query(Disease).filter_by(name=disease_name).first()
            if disease:
                result = {
                    'id': disease.id,
                    'name': disease.name,
                    'description': disease.description
                }
                self._set_cache(cache_key, result, ttl=3600)
                return result
        finally:
            session.close()
        return None
    
    def get_recommendations(self, disease_name: str) -> Dict:
        cache_key = self._get_cache_key("recommendations", disease_name)
        cached = self._get_from_cache(cache_key)
        
        if cached:
            return cached
        
        session = get_session()
        try:
            disease = session.query(Disease).filter_by(name=disease_name).first()
            if not disease:
                return {}
            
            # Get medications
            medications = session.query(Medication).filter_by(disease_id=disease.id).all()
            med_list = [med.name for med in medications]
            
            # Get precautions
            precautions = session.query(Precaution).filter_by(disease_id=disease.id).order_by(Precaution.priority).all()
            prec_list = [prec.description for prec in precautions]
            
            # Get diet recommendations
            diets = session.query(Diet).filter_by(disease_id=disease.id).all()
            diet_list = [diet.recommendation for diet in diets]
            
            # Get workout recommendations
            workouts = session.query(Workout).filter_by(disease_id=disease.id).all()
            workout_list = [workout.exercise for workout in workouts]
            
            result = {
                'disease': disease_name,
                'description': disease.description,
                'medications': med_list,
                'precautions': prec_list,
                'diet': diet_list,
                'workout': workout_list
            }
            
            self._set_cache(cache_key, result, ttl=1800)  # 30 minutes
            return result
            
        finally:
            session.close()
    
    def log_prediction(self, user_id: str, symptoms: List[str], predicted_disease: str, confidence: float):
        session = get_session()
        try:
            log_entry = PredictionLog(
                user_id=user_id,
                symptoms=json.dumps(symptoms),
                predicted_disease=predicted_disease,
                confidence=str(confidence)
            )
            session.add(log_entry)
            session.commit()
        except Exception as e:
            session.rollback()
            print(f"Failed to log prediction: {e}")
        finally:
            session.close()
    
    def get_user_prediction_history(self, user_id: str, limit: int = 10) -> List[Dict]:
        cache_key = self._get_cache_key("history", f"{user_id}:{limit}")
        cached = self._get_from_cache(cache_key)
        
        if cached:
            return cached
        
        session = get_session()
        try:
            logs = session.query(PredictionLog).filter_by(user_id=user_id).order_by(PredictionLog.timestamp.desc()).limit(limit).all()
            
            result = []
            for log in logs:
                result.append({
                    'symptoms': json.loads(log.symptoms),
                    'predicted_disease': log.predicted_disease,
                    'confidence': log.confidence,
                    'timestamp': log.timestamp.isoformat()
                })
            
            self._set_cache(cache_key, result, ttl=300)  # 5 minutes
            return result
            
        finally:
            session.close()
    
    def invalidate_cache(self, pattern: str = None):
        if not self.redis_client:
            return
        try:
            if pattern:
                keys = self.redis_client.keys(f"medicare:{pattern}:*")
                if keys:
                    self.redis_client.delete(*keys)
            else:
                self.redis_client.flushdb()
        except:
            pass
