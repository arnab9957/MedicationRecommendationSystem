class AccessibilityManager {
  constructor() {
    this.preferences = this.loadPreferences();
    this.init();
  }

  init() {
    this.setupKeyboardNavigation();
    this.setupScreenReaderSupport();
    this.setupAccessibilityControls();
    this.applyPreferences();
    this.setupFormValidation();
  }

  loadPreferences() {
    const saved = localStorage.getItem('accessibility_preferences');
    return saved ? JSON.parse(saved) : {
      highContrast: false,
      largeText: false,
      reducedMotion: false,
      screenReader: false
    };
  }

  savePreferences() {
    localStorage.setItem('accessibility_preferences', JSON.stringify(this.preferences));
  }

  setupKeyboardNavigation() {
    // Skip link functionality
    const skipLink = document.createElement('a');
    skipLink.href = '#main-content';
    skipLink.className = 'skip-link';
    skipLink.textContent = this.translate('skip_to_content');
    document.body.insertBefore(skipLink, document.body.firstChild);

    // Focus management
    document.addEventListener('keydown', (e) => {
      // Escape key to close modals/dropdowns
      if (e.key === 'Escape') {
        const activeModal = document.querySelector('.modal.show');
        if (activeModal) {
          activeModal.querySelector('.btn-close')?.click();
        }
      }

      // Tab trapping in modals
      if (e.key === 'Tab') {
        const activeModal = document.querySelector('.modal.show');
        if (activeModal) {
          this.trapFocus(e, activeModal);
        }
      }
    });
  }

  trapFocus(e, container) {
    const focusableElements = container.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    const firstElement = focusableElements[0];
    const lastElement = focusableElements[focusableElements.length - 1];

    if (e.shiftKey && document.activeElement === firstElement) {
      e.preventDefault();
      lastElement.focus();
    } else if (!e.shiftKey && document.activeElement === lastElement) {
      e.preventDefault();
      firstElement.focus();
    }
  }

  setupScreenReaderSupport() {
    // Add ARIA live regions
    const liveRegion = document.createElement('div');
    liveRegion.setAttribute('aria-live', 'polite');
    liveRegion.setAttribute('aria-atomic', 'true');
    liveRegion.className = 'sr-only';
    liveRegion.id = 'live-region';
    document.body.appendChild(liveRegion);

    // Announce page changes
    this.announceToScreenReader = (message) => {
      const liveRegion = document.getElementById('live-region');
      if (liveRegion) {
        liveRegion.textContent = message;
        setTimeout(() => {
          liveRegion.textContent = '';
        }, 1000);
      }
    };
  }

  setupAccessibilityControls() {
    const controlsHTML = `
      <div id="accessibility-controls" class="position-fixed bottom-0 end-0 m-3" style="z-index: 1040;">
        <button class="btn btn-secondary btn-sm" type="button" data-bs-toggle="collapse" 
                data-bs-target="#accessibility-panel" aria-expanded="false" 
                aria-controls="accessibility-panel" aria-label="${this.translate('accessibility_options')}">
          <i class="fas fa-universal-access"></i>
        </button>
        <div class="collapse mt-2" id="accessibility-panel">
          <div class="card card-body">
            <h6>${this.translate('accessibility_options')}</h6>
            <div class="form-check form-switch">
              <input class="form-check-input" type="checkbox" id="high-contrast-toggle">
              <label class="form-check-label" for="high-contrast-toggle">
                ${this.translate('high_contrast')}
              </label>
            </div>
            <div class="form-check form-switch">
              <input class="form-check-input" type="checkbox" id="large-text-toggle">
              <label class="form-check-label" for="large-text-toggle">
                ${this.translate('large_text')}
              </label>
            </div>
            <div class="form-check form-switch">
              <input class="form-check-input" type="checkbox" id="screen-reader-toggle">
              <label class="form-check-label" for="screen-reader-toggle">
                ${this.translate('screen_reader')}
              </label>
            </div>
          </div>
        </div>
      </div>
    `;

    document.body.insertAdjacentHTML('beforeend', controlsHTML);

    // Setup event listeners
    document.getElementById('high-contrast-toggle').addEventListener('change', (e) => {
      this.toggleHighContrast(e.target.checked);
    });

    document.getElementById('large-text-toggle').addEventListener('change', (e) => {
      this.toggleLargeText(e.target.checked);
    });

    document.getElementById('screen-reader-toggle').addEventListener('change', (e) => {
      this.toggleScreenReaderMode(e.target.checked);
    });
  }

  applyPreferences() {
    document.getElementById('high-contrast-toggle').checked = this.preferences.highContrast;
    document.getElementById('large-text-toggle').checked = this.preferences.largeText;
    document.getElementById('screen-reader-toggle').checked = this.preferences.screenReader;

    if (this.preferences.highContrast) {
      document.body.classList.add('high-contrast');
    }
    if (this.preferences.largeText) {
      document.body.classList.add('large-text');
    }
    if (this.preferences.screenReader) {
      this.enableScreenReaderMode();
    }
  }

  toggleHighContrast(enabled) {
    this.preferences.highContrast = enabled;
    document.body.classList.toggle('high-contrast', enabled);
    this.savePreferences();
    this.announceToScreenReader(
      enabled ? 'High contrast mode enabled' : 'High contrast mode disabled'
    );
  }

  toggleLargeText(enabled) {
    this.preferences.largeText = enabled;
    document.body.classList.toggle('large-text', enabled);
    this.savePreferences();
    this.announceToScreenReader(
      enabled ? 'Large text mode enabled' : 'Large text mode disabled'
    );
  }

  toggleScreenReaderMode(enabled) {
    this.preferences.screenReader = enabled;
    this.savePreferences();
    
    if (enabled) {
      this.enableScreenReaderMode();
    } else {
      this.disableScreenReaderMode();
    }
  }

  enableScreenReaderMode() {
    // Add more descriptive labels
    document.querySelectorAll('button').forEach(btn => {
      if (!btn.getAttribute('aria-label') && btn.textContent.trim()) {
        btn.setAttribute('aria-label', btn.textContent.trim());
      }
    });

    // Add form descriptions
    document.querySelectorAll('input, select, textarea').forEach(input => {
      if (!input.getAttribute('aria-describedby')) {
        const label = document.querySelector(`label[for="${input.id}"]`);
        if (label) {
          const description = `${label.textContent} input field`;
          input.setAttribute('aria-label', description);
        }
      }
    });
  }

  disableScreenReaderMode() {
    // Remove added aria-labels
    document.querySelectorAll('[aria-label]').forEach(el => {
      if (!el.hasAttribute('data-original-aria-label')) {
        el.removeAttribute('aria-label');
      }
    });
  }

  setupFormValidation() {
    // Enhanced form validation with accessibility
    document.addEventListener('submit', (e) => {
      const form = e.target;
      if (form.tagName === 'FORM') {
        this.validateForm(form, e);
      }
    });

    // Real-time validation
    document.addEventListener('blur', (e) => {
      if (e.target.matches('input, select, textarea')) {
        this.validateField(e.target);
      }
    }, true);
  }

  validateForm(form, event) {
    const errors = [];
    const requiredFields = form.querySelectorAll('[required]');

    requiredFields.forEach(field => {
      if (!field.value.trim()) {
        errors.push({
          field,
          message: this.translate('required_field')
        });
      }
    });

    // Age validation
    const ageField = form.querySelector('#age');
    if (ageField && ageField.value) {
      const age = parseInt(ageField.value);
      if (age < 1 || age > 120) {
        errors.push({
          field: ageField,
          message: this.translate('invalid_age')
        });
      }
    }

    if (errors.length > 0) {
      event.preventDefault();
      this.displayErrors(errors);
      errors[0].field.focus();
    }
  }

  validateField(field) {
    this.clearFieldError(field);

    if (field.hasAttribute('required') && !field.value.trim()) {
      this.showFieldError(field, this.translate('required_field'));
      return false;
    }

    if (field.id === 'age' && field.value) {
      const age = parseInt(field.value);
      if (age < 1 || age > 120) {
        this.showFieldError(field, this.translate('invalid_age'));
        return false;
      }
    }

    return true;
  }

  showFieldError(field, message) {
    field.classList.add('is-invalid');
    field.setAttribute('aria-invalid', 'true');

    let errorDiv = field.parentNode.querySelector('.invalid-feedback');
    if (!errorDiv) {
      errorDiv = document.createElement('div');
      errorDiv.className = 'invalid-feedback';
      field.parentNode.appendChild(errorDiv);
    }

    errorDiv.textContent = message;
    field.setAttribute('aria-describedby', errorDiv.id || 'error-' + field.id);
  }

  clearFieldError(field) {
    field.classList.remove('is-invalid');
    field.removeAttribute('aria-invalid');
    
    const errorDiv = field.parentNode.querySelector('.invalid-feedback');
    if (errorDiv) {
      errorDiv.remove();
    }
  }

  displayErrors(errors) {
    const errorSummary = document.createElement('div');
    errorSummary.className = 'alert alert-danger';
    errorSummary.setAttribute('role', 'alert');
    errorSummary.innerHTML = `
      <h6>Please correct the following errors:</h6>
      <ul>
        ${errors.map(error => `<li>${error.message}</li>`).join('')}
      </ul>
    `;

    const form = errors[0].field.closest('form');
    form.insertBefore(errorSummary, form.firstChild);

    // Announce errors to screen reader
    this.announceToScreenReader(`${errors.length} validation errors found`);

    // Remove error summary after 10 seconds
    setTimeout(() => {
      errorSummary.remove();
    }, 10000);
  }

  translate(key) {
    // Simple translation function - integrate with your i18n system
    const translations = window.translations || {};
    return translations[key] || key;
  }
}

// Initialize accessibility manager
document.addEventListener('DOMContentLoaded', () => {
  window.accessibilityManager = new AccessibilityManager();
});
