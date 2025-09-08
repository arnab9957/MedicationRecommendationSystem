import json
import os
from flask import request, session
from typing import Dict, Optional

class I18nService:
    def __init__(self):
        self.translations = {}
        self.default_language = 'en'
        self.supported_languages = ['en', 'es', 'fr', 'de', 'zh', 'ar', 'hi']
        self.load_translations()
    
    def load_translations(self):
        """Load translation files"""
        translations_dir = os.path.join(os.path.dirname(__file__), 'locales')
        
        for lang in self.supported_languages:
            file_path = os.path.join(translations_dir, f'{lang}.json')
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.translations[lang] = json.load(f)
            except FileNotFoundError:
                self.translations[lang] = {}
    
    def get_language(self) -> str:
        """Get current language from session or browser"""
        # Check session first
        if 'language' in session:
            return session['language']
        
        # Check Accept-Language header
        if request and request.headers.get('Accept-Language'):
            browser_langs = request.headers.get('Accept-Language').split(',')
            for lang in browser_langs:
                lang_code = lang.split(';')[0].strip()[:2].lower()
                if lang_code in self.supported_languages:
                    return lang_code
        
        return self.default_language
    
    def set_language(self, language: str) -> bool:
        """Set user's preferred language"""
        if language in self.supported_languages:
            session['language'] = language
            return True
        return False
    
    def translate(self, key: str, language: Optional[str] = None, **kwargs) -> str:
        """Translate a key to the specified language"""
        if not language:
            language = self.get_language()
        
        # Get translation from language file
        translation = self.translations.get(language, {}).get(key)
        
        # Fallback to English if not found
        if not translation and language != self.default_language:
            translation = self.translations.get(self.default_language, {}).get(key)
        
        # Fallback to key if no translation found
        if not translation:
            translation = key
        
        # Format with parameters
        try:
            return translation.format(**kwargs)
        except (KeyError, ValueError):
            return translation
    
    def get_all_translations(self, language: Optional[str] = None) -> Dict:
        """Get all translations for a language"""
        if not language:
            language = self.get_language()
        
        return self.translations.get(language, {})
    
    def get_language_info(self) -> Dict:
        """Get language information"""
        return {
            'current': self.get_language(),
            'supported': self.supported_languages,
            'rtl_languages': ['ar', 'he', 'fa']
        }

# Global instance
i18n = I18nService()
