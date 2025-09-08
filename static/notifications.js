class NotificationManager {
  constructor() {
    this.vapidPublicKey = 'BEl62iUYgUivxIkv69yViEuiBIa40HI80NqIUHI5aaIXgPKjVQF5h4FUd3TbQrdqdVXJApSwzx6VDKgHcHwqOfw';
    this.isSupported = 'serviceWorker' in navigator && 'PushManager' in window;
    this.permission = Notification.permission;
  }

  async requestPermission() {
    if (!this.isSupported) {
      throw new Error('Push notifications not supported');
    }

    const permission = await Notification.requestPermission();
    this.permission = permission;
    return permission === 'granted';
  }

  async subscribe(userId, notificationTypes = ['health_reminders', 'medication_alerts']) {
    if (!this.isSupported || this.permission !== 'granted') {
      return false;
    }

    try {
      const registration = await navigator.serviceWorker.ready;
      
      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: this.urlBase64ToUint8Array(this.vapidPublicKey)
      });

      const subscriptionData = {
        endpoint: subscription.endpoint,
        keys: {
          p256dh: this.arrayBufferToBase64(subscription.getKey('p256dh')),
          auth: this.arrayBufferToBase64(subscription.getKey('auth'))
        },
        types: notificationTypes
      };

      const response = await fetch('/notifications/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          subscription: subscriptionData,
          consent: true
        })
      });

      const result = await response.json();
      return result.success;

    } catch (error) {
      console.error('Subscription failed:', error);
      return false;
    }
  }

  async unsubscribe(userId) {
    try {
      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.getSubscription();
      
      if (subscription) {
        await subscription.unsubscribe();
      }

      const response = await fetch('/notifications/unsubscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId })
      });

      const result = await response.json();
      return result.success;

    } catch (error) {
      console.error('Unsubscribe failed:', error);
      return false;
    }
  }

  async scheduleHealthReminder(userId, reminderData) {
    try {
      const response = await fetch('/notifications/schedule', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          reminder: reminderData
        })
      });

      const result = await response.json();
      return result.reminder_id;

    } catch (error) {
      console.error('Schedule reminder failed:', error);
      return null;
    }
  }

  showLocalNotification(title, message, options = {}) {
    if (this.permission === 'granted') {
      new Notification(title, {
        body: message,
        icon: '/static/icon-192x192.png',
        badge: '/static/badge-72x72.png',
        ...options
      });
    }
  }

  urlBase64ToUint8Array(base64String) {
    const padding = '='.repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding)
      .replace(/-/g, '+')
      .replace(/_/g, '/');

    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);

    for (let i = 0; i < rawData.length; ++i) {
      outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
  }

  arrayBufferToBase64(buffer) {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return window.btoa(binary);
  }
}

// Health reminder templates
const HealthReminders = {
  medicationReminder: (medicationName, time) => ({
    title: 'Medication Reminder',
    message: `Time to take your ${medicationName}`,
    scheduled_time: time,
    recurring: true,
    interval_hours: 24
  }),

  appointmentReminder: (doctorName, date) => ({
    title: 'Appointment Reminder',
    message: `You have an appointment with Dr. ${doctorName} tomorrow`,
    scheduled_time: date,
    recurring: false
  }),

  healthCheckup: () => ({
    title: 'Health Checkup',
    message: 'It\'s time for your regular health checkup',
    scheduled_time: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(), // 30 days
    recurring: true,
    interval_hours: 24 * 30 // Monthly
  }),

  symptomFollowup: (condition) => ({
    title: 'Symptom Follow-up',
    message: `How are you feeling after your ${condition} diagnosis? Please update your status.`,
    scheduled_time: new Date(Date.now() + 3 * 24 * 60 * 60 * 1000).toISOString(), // 3 days
    recurring: false
  })
};

// Initialize notification manager
const notificationManager = new NotificationManager();

// Notification consent UI
function showNotificationConsent() {
  const consentHTML = `
    <div id="notification-consent" class="alert alert-info alert-dismissible fade show" role="alert">
      <h6><i class="fas fa-bell"></i> Enable Health Notifications</h6>
      <p>Get reminders for medications, appointments, and health checkups.</p>
      <div class="btn-group">
        <button class="btn btn-sm btn-primary" onclick="enableNotifications()">Enable</button>
        <button class="btn btn-sm btn-secondary" onclick="dismissNotificationConsent()">Not Now</button>
      </div>
    </div>
  `;
  
  const container = document.getElementById('notification-container') || document.body;
  container.insertAdjacentHTML('afterbegin', consentHTML);
}

async function enableNotifications() {
  const userId = getCurrentUserId(); // Implement based on your auth system
  
  try {
    const granted = await notificationManager.requestPermission();
    if (granted) {
      const success = await notificationManager.subscribe(userId);
      if (success) {
        notificationManager.showLocalNotification(
          'Notifications Enabled',
          'You will now receive health reminders and important updates.'
        );
        dismissNotificationConsent();
      }
    }
  } catch (error) {
    console.error('Failed to enable notifications:', error);
  }
}

function dismissNotificationConsent() {
  const consent = document.getElementById('notification-consent');
  if (consent) {
    consent.remove();
  }
}

// Auto-show consent if not already granted
if (notificationManager.isSupported && notificationManager.permission === 'default') {
  setTimeout(showNotificationConsent, 3000); // Show after 3 seconds
}
