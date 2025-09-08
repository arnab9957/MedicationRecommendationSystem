-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create indexes for better performance
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_diseases_name_gin ON diseases USING gin(to_tsvector('english', name));
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_symptoms_name_gin ON symptoms USING gin(to_tsvector('english', name));

-- Create materialized view for fast symptom lookups
CREATE MATERIALIZED VIEW IF NOT EXISTS symptom_disease_mapping AS
SELECT 
    s.name as symptom_name,
    s.id as symptom_id,
    d.name as disease_name,
    d.id as disease_id
FROM symptoms s
JOIN disease_symptoms ds ON s.id = ds.symptom_id
JOIN diseases d ON ds.disease_id = d.id;

CREATE UNIQUE INDEX IF NOT EXISTS idx_symptom_disease_mapping ON symptom_disease_mapping(symptom_id, disease_id);

-- Create function to refresh materialized view
CREATE OR REPLACE FUNCTION refresh_symptom_mapping()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY symptom_disease_mapping;
END;
$$ LANGUAGE plpgsql;

-- Set up connection limits and performance settings
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;
