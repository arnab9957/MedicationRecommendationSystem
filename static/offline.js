class OfflineManager {
  constructor() {
    this.isOnline = navigator.onLine;
    this.initDB();
    this.setupEventListeners();
    this.loadOfflineData();
  }

  async initDB() {
    this.db = await new Promise((resolve, reject) => {
      const request = indexedDB.open('MedicareAI', 1);
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve(request.result);
      request.onupgradeneeded = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains('offline_predictions')) {
          db.createObjectStore('offline_predictions', { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains('symptoms_cache')) {
          db.createObjectStore('symptoms_cache', { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains('basic_recommendations')) {
          db.createObjectStore('basic_recommendations', { keyPath: 'disease' });
        }
      };
    });
  }

  setupEventListeners() {
    window.addEventListener('online', () => {
      this.isOnline = true;
      this.syncOfflineData();
      this.updateUI();
    });

    window.addEventListener('offline', () => {
      this.isOnline = false;
      this.updateUI();
    });
  }

  async loadOfflineData() {
    // Cache basic symptoms and recommendations for offline use
    const symptoms = [
      'headache', 'fever', 'cough', 'nausea', 'fatigue', 'dizziness',
      'chest_pain', 'back_pain', 'stomach_pain', 'joint_pain'
    ];
    
    const basicRecommendations = {
      'Common Cold': {
        medications: ['Rest', 'Fluids', 'Pain relievers'],
        precautions: ['Stay hydrated', 'Get rest', 'Avoid others', 'Wash hands']
      },
      'Headache': {
        medications: ['Pain relievers', 'Rest'],
        precautions: ['Stay hydrated', 'Avoid bright lights', 'Rest in quiet room']
      },
      'Fever': {
        medications: ['Fever reducers', 'Fluids'],
        precautions: ['Monitor temperature', 'Stay hydrated', 'Rest', 'Seek medical help if high']
      }
    };

    const tx = this.db.transaction(['symptoms_cache', 'basic_recommendations'], 'readwrite');
    
    // Store symptoms
    const symptomsStore = tx.objectStore('symptoms_cache');
    symptoms.forEach((symptom, index) => {
      symptomsStore.put({ id: index, name: symptom });
    });

    // Store basic recommendations
    const recsStore = tx.objectStore('basic_recommendations');
    Object.entries(basicRecommendations).forEach(([disease, data]) => {
      recsStore.put({ disease, ...data });
    });
  }

  async offlinePredict(symptoms) {
    // Simple offline prediction logic
    const symptomKeywords = {
      'fever': ['Common Cold', 'Fever'],
      'headache': ['Headache', 'Migraine'],
      'cough': ['Common Cold', 'Bronchial Asthma'],
      'nausea': ['Gastroenteritis'],
      'fatigue': ['Common Cold', 'Anemia']
    };

    let possibleConditions = new Set();
    
    symptoms.forEach(symptom => {
      if (symptomKeywords[symptom.toLowerCase()]) {
        symptomKeywords[symptom.toLowerCase()].forEach(condition => {
          possibleConditions.add(condition);
        });
      }
    });

    const prediction = possibleConditions.size > 0 
      ? Array.from(possibleConditions)[0] 
      : 'Common Cold';

    // Get basic recommendations
    const tx = this.db.transaction(['basic_recommendations'], 'readonly');
    const store = tx.objectStore('basic_recommendations');
    const recommendations = await store.get(prediction);

    return {
      prediction,
      confidence_score: 0.6,
      offline_mode: true,
      recommendations: recommendations || {
        medications: ['Consult healthcare provider'],
        precautions: ['Monitor symptoms', 'Seek medical attention if worsening']
      },
      warning: 'This is a basic offline assessment. Please consult a healthcare provider for accurate diagnosis.'
    };
  }

  async storeOfflinePrediction(data) {
    const tx = this.db.transaction(['offline_predictions'], 'readwrite');
    const store = tx.objectStore('offline_predictions');
    
    const prediction = {
      id: Date.now(),
      data,
      timestamp: new Date().toISOString(),
      synced: false
    };
    
    await store.add(prediction);
    
    // Register background sync if available
    if ('serviceWorker' in navigator && 'sync' in window.ServiceWorkerRegistration.prototype) {
      const registration = await navigator.serviceWorker.ready;
      await registration.sync.register('background-sync-predictions');
    }
  }

  async syncOfflineData() {
    if (!this.isOnline) return;

    const tx = this.db.transaction(['offline_predictions'], 'readwrite');
    const store = tx.objectStore('offline_predictions');
    const predictions = await store.getAll();

    for (const prediction of predictions) {
      try {
        const response = await fetch('/predict/enhanced', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(prediction.data)
        });

        if (response.ok) {
          await store.delete(prediction.id);
        }
      } catch (error) {
        console.log('Failed to sync prediction:', prediction.id);
      }
    }
  }

  updateUI() {
    const statusElement = document.getElementById('connection-status');
    if (statusElement) {
      statusElement.textContent = this.isOnline ? 'Online' : 'Offline';
      statusElement.className = this.isOnline ? 'online' : 'offline';
    }

    const offlineWarning = document.getElementById('offline-warning');
    if (offlineWarning) {
      offlineWarning.style.display = this.isOnline ? 'none' : 'block';
    }
  }
}

// Initialize offline manager
const offlineManager = new OfflineManager();

// Override prediction function for offline support
async function enhancedPredict(symptoms, patientData = {}) {
  if (!offlineManager.isOnline) {
    const result = await offlineManager.offlinePredict(symptoms);
    await offlineManager.storeOfflinePrediction({
      symptoms,
      ...patientData,
      offline_prediction: result
    });
    return result;
  }

  try {
    const response = await fetch('/predict/enhanced', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ symptoms, ...patientData })
    });
    
    return await response.json();
  } catch (error) {
    // Fallback to offline prediction
    return await offlineManager.offlinePredict(symptoms);
  }
}
