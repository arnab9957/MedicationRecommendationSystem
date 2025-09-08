const CACHE_NAME = 'medicare-ai-v1';
const OFFLINE_URL = '/offline.html';

const CACHE_URLS = [
  '/',
  '/static/custom.css',
  '/static/offline.js',
  '/offline.html',
  'https://cdn.jsdelivr.net/npm/bootstrap@5.3.1/dist/css/bootstrap.min.css',
  'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(CACHE_URLS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(cacheNames => {
      return Promise.all(
        cacheNames.map(cacheName => {
          if (cacheName !== CACHE_NAME) {
            return caches.delete(cacheName);
          }
        })
      );
    }).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request)
        .catch(() => caches.match(OFFLINE_URL))
    );
  } else {
    event.respondWith(
      caches.match(event.request)
        .then(response => response || fetch(event.request))
        .catch(() => {
          if (event.request.destination === 'image') {
            return new Response('<svg>...</svg>', {
              headers: { 'Content-Type': 'image/svg+xml' }
            });
          }
        })
    );
  }
});

// Background sync for offline predictions
self.addEventListener('sync', event => {
  if (event.tag === 'background-sync-predictions') {
    event.waitUntil(syncPredictions());
  }
});

async function syncPredictions() {
  const db = await openDB();
  const tx = db.transaction(['offline_predictions'], 'readonly');
  const store = tx.objectStore('offline_predictions');
  const predictions = await store.getAll();
  
  for (const prediction of predictions) {
    try {
      await fetch('/predict/enhanced', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(prediction.data)
      });
      
      // Remove from offline storage after successful sync
      const deleteTx = db.transaction(['offline_predictions'], 'readwrite');
      const deleteStore = deleteTx.objectStore('offline_predictions');
      await deleteStore.delete(prediction.id);
    } catch (error) {
      console.log('Sync failed for prediction:', prediction.id);
    }
  }
}

function openDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('MedicareAI', 1);
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains('offline_predictions')) {
        db.createObjectStore('offline_predictions', { keyPath: 'id' });
      }
    };
  });
}
