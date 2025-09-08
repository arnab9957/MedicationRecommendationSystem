# MediCare AI - Project Structure

```
MedicationRecommendationSystem/
├── README.md                          # Main documentation
├── PROJECT_STRUCTURE.md              # This file
├── requirements*.txt                  # Python dependencies
├── .gitignore                        # Git ignore rules
├── .env.example                      # Environment variables template
├── pytest.ini                       # Test configuration
├── .trivyignore                     # Security scan ignore rules
│
├── src/                              # Source code
│   ├── app.py                       # Main Flask application
│   ├── api/                         # API services and integrations
│   │   ├── ml-service/             # Machine learning API service
│   │   ├── recommendation-service/  # Recommendation API service
│   │   ├── monitoring-service/     # Monitoring and analytics
│   │   ├── fhir_service.py         # FHIR integration
│   │   ├── hl7_service.py          # HL7 message processing
│   │   ├── webhook_service.py      # Webhook management
│   │   ├── telemedicine_service.py # Telemedicine integration
│   │   ├── pharmacy_service.py     # Pharmacy integration
│   │   ├── insurance_service.py    # Insurance verification
│   │   ├── orchestrator.py         # Integration orchestrator
│   │   ├── push_service.py         # Push notifications
│   │   └── i18n_routes.py          # Internationalization routes
│   ├── ml/                          # Machine learning components
│   │   ├── train_model_fixed.py    # Model training script
│   │   ├── enhanced_predictor.py   # Enhanced ML predictor
│   │   ├── patient_profile.py      # Patient profiling
│   │   └── feedback_system.py      # Feedback and learning
│   ├── database/                    # Database components
│   │   └── service.py              # Database service layer
│   └── utils/                       # Utility functions
│       ├── model_loader.py         # Model loading utilities
│       └── translations.py         # Translation service
│
├── config/                          # Configuration files
│   ├── app_config.py               # Application configuration
│   ├── database_config.py          # Database configuration
│   └── logging_config.py           # Logging configuration
│
├── data/                           # Data files
│   ├── raw/                        # Raw data files
│   ├── processed/                  # Processed data files
│   ├── models/                     # Trained ML models
│   │   ├── svc.pkl                # SVM model
│   │   ├── label_encoder.pkl      # Label encoder
│   │   └── feature_names.pkl      # Feature names
│   └── Training.csv               # Training dataset
│
├── static/                         # Static web assets
│   ├── css/                       # Stylesheets
│   │   ├── custom.css             # Custom styles
│   │   └── accessibility.css      # Accessibility styles
│   ├── js/                        # JavaScript files
│   │   ├── offline.js             # Offline functionality
│   │   ├── notifications.js       # Push notifications
│   │   └── accessibility.js       # Accessibility features
│   ├── images/                    # Image assets
│   ├── icons/                     # PWA icons
│   ├── sw.js                      # Service worker
│   └── manifest.json              # PWA manifest
│
├── templates/                      # HTML templates
│   ├── layouts/                   # Base layouts
│   ├── components/                # Reusable components
│   ├── index_enhanced.html        # Enhanced main page
│   ├── accessible_index.html      # Accessible version
│   └── offline.html               # Offline page
│
├── tests/                          # Test files
│   ├── unit/                      # Unit tests
│   │   └── test_predictor.py      # ML predictor tests
│   ├── integration/               # Integration tests
│   │   └── test_api.py            # API integration tests
│   ├── e2e/                       # End-to-end tests
│   ├── accessibility_test.py      # Accessibility tests
│   └── model_validation.py        # Model validation tests
│
├── deployment/                     # Deployment configurations
│   ├── docker/                    # Docker configurations
│   │   ├── docker-compose.yml     # Basic Docker Compose
│   │   ├── docker-compose.enhanced.yml # Enhanced features
│   │   └── Dockerfile*            # Various Dockerfiles
│   ├── k8s/                       # Kubernetes manifests
│   │   ├── base/                  # Base configurations
│   │   ├── overlays/              # Environment overlays
│   │   │   ├── staging/           # Staging environment
│   │   │   └── production/        # Production environment
│   │   ├── monitoring-stack.yaml  # Monitoring deployment
│   │   └── integration-services.yaml # Integration services
│   └── terraform/                 # Infrastructure as Code
│       ├── aws/                   # AWS configurations
│       ├── gcp/                   # Google Cloud configurations
│       └── azure/                 # Azure configurations
│
├── monitoring/                     # Monitoring configurations
│   ├── grafana/                   # Grafana dashboards
│   │   └── grafana-dashboard.json # Healthcare dashboard
│   ├── prometheus/                # Prometheus configuration
│   │   ├── prometheus.yml         # Main config
│   │   └── alert_rules.yml        # Alert rules
│   ├── logstash.conf              # Logstash configuration
│   ├── metrics.py                 # Metrics collection
│   ├── logging_config.py          # Structured logging
│   └── healthcare_monitor.py      # Healthcare-specific monitoring
│
├── scripts/                        # Utility scripts
│   ├── deploy_k8s.sh              # Kubernetes deployment
│   ├── deploy_monitoring.sh       # Monitoring deployment
│   ├── deploy_enhanced.sh         # Enhanced features deployment
│   └── blue-green-deploy.sh       # Blue-green deployment
│
├── docs/                          # Documentation
│   ├── api/                       # API documentation
│   ├── architecture.md            # Architecture guide
│   ├── deployment.md              # Deployment guide
│   ├── security.md                # Security documentation
│   └── accessibility.md           # Accessibility guide
│
├── logs/                          # Application logs
│   ├── application.log            # Main application logs
│   ├── audit.log                  # HIPAA audit logs
│   └── error.log                  # Error logs
│
└── .github/                       # GitHub workflows
    └── workflows/
        ├── ci-cd.yml              # CI/CD pipeline
        ├── security-scan.yml     # Security scanning
        └── accessibility-test.yml # Accessibility testing
```

## 📁 Directory Descriptions

### `/src/` - Source Code
- **`app.py`** - Main Flask application entry point
- **`api/`** - All API services and integrations
- **`ml/`** - Machine learning components and models
- **`database/`** - Database access layer
- **`utils/`** - Shared utility functions

### `/config/` - Configuration
- Application, database, and logging configurations
- Environment-specific settings

### `/data/` - Data Management
- **`raw/`** - Original, unprocessed data
- **`processed/`** - Cleaned and processed data
- **`models/`** - Trained machine learning models

### `/static/` - Web Assets
- **`css/`** - Stylesheets including accessibility styles
- **`js/`** - JavaScript for PWA and accessibility features
- **`icons/`** - PWA icons and favicons

### `/templates/` - HTML Templates
- **`layouts/`** - Base HTML layouts
- **`components/`** - Reusable template components

### `/tests/` - Testing
- **`unit/`** - Unit tests for individual components
- **`integration/`** - API and service integration tests
- **`e2e/`** - End-to-end user workflow tests

### `/deployment/` - Deployment Configurations
- **`docker/`** - Docker and Docker Compose files
- **`k8s/`** - Kubernetes manifests and overlays
- **`terraform/`** - Infrastructure as Code

### `/monitoring/` - Observability
- **`grafana/`** - Dashboard configurations
- **`prometheus/`** - Metrics and alerting rules
- Logging and monitoring service configurations

### `/scripts/` - Automation
- Deployment, setup, and maintenance scripts

### `/docs/` - Documentation
- API documentation, architecture guides, deployment instructions

## 🚀 Quick Navigation

### Development
```bash
src/app.py                    # Start here - main application
src/ml/train_model_fixed.py   # Train ML models
tests/                        # Run tests
```

### Deployment
```bash
deployment/docker/            # Docker deployment
deployment/k8s/              # Kubernetes deployment
scripts/deploy_*.sh          # Deployment scripts
```

### Configuration
```bash
config/                      # App configuration
requirements*.txt            # Dependencies
.env.example                 # Environment setup
```

### Monitoring
```bash
monitoring/                  # Monitoring setup
logs/                       # Application logs
```

This organized structure follows industry best practices for maintainable, scalable healthcare applications.
