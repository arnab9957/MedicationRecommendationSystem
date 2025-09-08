import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from axe_selenium_python import Axe

class TestAccessibility:
    @pytest.fixture
    def driver(self):
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        driver = webdriver.Chrome(options=options)
        yield driver
        driver.quit()
    
    def test_wcag_compliance(self, driver):
        """Test WCAG 2.1 AA compliance using axe-core"""
        driver.get('http://localhost:5000')
        
        axe = Axe(driver)
        axe.inject()
        
        # Run accessibility scan
        results = axe.run()
        
        # Assert no violations
        assert len(results['violations']) == 0, f"Accessibility violations found: {results['violations']}"
    
    def test_keyboard_navigation(self, driver):
        """Test keyboard navigation functionality"""
        driver.get('http://localhost:5000')
        
        # Test skip link
        skip_link = driver.find_element(By.CLASS_NAME, 'skip-link')
        skip_link.send_keys(Keys.ENTER)
        
        # Verify focus moved to main content
        main_content = driver.find_element(By.ID, 'main-content')
        assert driver.switch_to.active_element == main_content
        
        # Test tab navigation through form
        symptoms_field = driver.find_element(By.ID, 'symptoms')
        symptoms_field.send_keys(Keys.TAB)
        
        # Verify next focusable element receives focus
        active_element = driver.switch_to.active_element
        assert active_element.get_attribute('id') == 'enable-personalization'
    
    def test_screen_reader_support(self, driver):
        """Test screen reader support elements"""
        driver.get('http://localhost:5000')
        
        # Check for ARIA landmarks
        main_element = driver.find_element(By.TAG_NAME, 'main')
        assert main_element.get_attribute('role') == 'main'
        
        # Check for proper heading structure
        h1_elements = driver.find_elements(By.TAG_NAME, 'h1')
        assert len(h1_elements) == 1, "Should have exactly one h1 element"
        
        # Check for form labels
        form_inputs = driver.find_elements(By.CSS_SELECTOR, 'input, select, textarea')
        for input_element in form_inputs:
            input_id = input_element.get_attribute('id')
            if input_id:
                label = driver.find_element(By.CSS_SELECTOR, f'label[for="{input_id}"]')
                assert label is not None, f"No label found for input {input_id}"
    
    def test_color_contrast(self, driver):
        """Test color contrast ratios"""
        driver.get('http://localhost:5000')
        
        # Enable high contrast mode
        accessibility_toggle = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-bs-target="#accessibility-panel"]'))
        )
        accessibility_toggle.click()
        
        high_contrast_toggle = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, 'high-contrast-toggle'))
        )
        high_contrast_toggle.click()
        
        # Verify high contrast class is applied
        body = driver.find_element(By.TAG_NAME, 'body')
        assert 'high-contrast' in body.get_attribute('class')
    
    def test_responsive_design(self, driver):
        """Test responsive design at different viewport sizes"""
        viewports = [
            (320, 568),   # Mobile
            (768, 1024),  # Tablet
            (1920, 1080)  # Desktop
        ]
        
        for width, height in viewports:
            driver.set_window_size(width, height)
            driver.get('http://localhost:5000')
            
            # Check that main content is visible
            main_content = driver.find_element(By.ID, 'main-content')
            assert main_content.is_displayed()
            
            # Check that form is usable
            symptoms_field = driver.find_element(By.ID, 'symptoms')
            assert symptoms_field.is_displayed()
            
            submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
            assert submit_button.is_displayed()
    
    def test_form_validation_accessibility(self, driver):
        """Test accessible form validation"""
        driver.get('http://localhost:5000')
        
        # Enable personalization to show required fields
        personalization_checkbox = driver.find_element(By.ID, 'enable-personalization')
        personalization_checkbox.click()
        
        # Try to submit form without required consent
        submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_button.click()
        
        # Check for accessible error messages
        error_messages = driver.find_elements(By.CLASS_NAME, 'invalid-feedback')
        assert len(error_messages) > 0, "No accessible error messages found"
        
        # Check that invalid fields have aria-invalid attribute
        invalid_fields = driver.find_elements(By.CSS_SELECTOR, '[aria-invalid="true"]')
        assert len(invalid_fields) > 0, "Invalid fields not marked with aria-invalid"
    
    def test_language_switching(self, driver):
        """Test multi-language support"""
        driver.get('http://localhost:5000')
        
        # Find language selector
        language_selector = driver.find_element(By.ID, 'language-selector')
        
        # Switch to Spanish
        language_selector.send_keys('Español')
        language_selector.send_keys(Keys.ENTER)
        
        # Wait for page reload and check Spanish content
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, 'h1'))
        )
        
        # Verify Spanish text is present
        page_source = driver.page_source
        assert 'Asistente de Salud' in page_source or 'Evaluación de Síntomas' in page_source

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
