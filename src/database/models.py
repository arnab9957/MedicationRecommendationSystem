from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

Base = declarative_base()

class Disease(Base):
    __tablename__ = 'diseases'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (Index('idx_disease_name', 'name'),)

class Symptom(Base):
    __tablename__ = 'symptoms'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    severity_weight = Column(Integer, default=1)
    
    __table_args__ = (Index('idx_symptom_name', 'name'),)

class DiseaseSymptom(Base):
    __tablename__ = 'disease_symptoms'
    
    id = Column(Integer, primary_key=True)
    disease_id = Column(Integer, nullable=False)
    symptom_id = Column(Integer, nullable=False)
    
    __table_args__ = (
        Index('idx_disease_symptom', 'disease_id', 'symptom_id'),
        Index('idx_symptom_disease', 'symptom_id', 'disease_id')
    )

class Medication(Base):
    __tablename__ = 'medications'
    
    id = Column(Integer, primary_key=True)
    disease_id = Column(Integer, nullable=False)
    name = Column(String(200), nullable=False)
    dosage = Column(String(100))
    
    __table_args__ = (Index('idx_medication_disease', 'disease_id'),)

class Precaution(Base):
    __tablename__ = 'precautions'
    
    id = Column(Integer, primary_key=True)
    disease_id = Column(Integer, nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(Integer, default=1)
    
    __table_args__ = (Index('idx_precaution_disease', 'disease_id'),)

class Diet(Base):
    __tablename__ = 'diets'
    
    id = Column(Integer, primary_key=True)
    disease_id = Column(Integer, nullable=False)
    recommendation = Column(Text, nullable=False)
    
    __table_args__ = (Index('idx_diet_disease', 'disease_id'),)

class Workout(Base):
    __tablename__ = 'workouts'
    
    id = Column(Integer, primary_key=True)
    disease_id = Column(Integer, nullable=False)
    exercise = Column(Text, nullable=False)
    duration = Column(String(50))
    
    __table_args__ = (Index('idx_workout_disease', 'disease_id'),)

class PredictionLog(Base):
    __tablename__ = 'prediction_logs'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(100), nullable=False)
    symptoms = Column(Text, nullable=False)
    predicted_disease = Column(String(100), nullable=False)
    confidence = Column(String(10))
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_prediction_user', 'user_id'),
        Index('idx_prediction_timestamp', 'timestamp')
    )

# Database connection with pooling
def create_db_engine():
    database_url = os.getenv('DATABASE_URL', 'postgresql://user:pass@localhost/medicare_db')
    return create_engine(
        database_url,
        pool_size=20,
        max_overflow=30,
        pool_pre_ping=True,
        pool_recycle=3600,
        echo=False
    )

def get_session():
    engine = create_db_engine()
    Session = sessionmaker(bind=engine)
    return Session()
