from flask import Blueprint, request, jsonify, session, render_template
from i18n.translations import i18n

i18n_bp = Blueprint('i18n', __name__)

@i18n_bp.route('/set-language', methods=['POST'])
def set_language():
    """Set user's preferred language"""
    data = request.get_json()
    language = data.get('language')
    
    if language and i18n.set_language(language):
        return jsonify({'success': True, 'language': language})
    
    return jsonify({'success': False, 'error': 'Invalid language'}), 400

@i18n_bp.route('/get-language')
def get_language():
    """Get current language and available languages"""
    return jsonify(i18n.get_language_info())

@i18n_bp.route('/translations/<language>')
def get_translations(language):
    """Get all translations for a specific language"""
    translations = i18n.get_all_translations(language)
    return jsonify(translations)

@i18n_bp.context_processor
def inject_i18n():
    """Inject i18n functions into template context"""
    current_lang = i18n.get_language()
    
    def translate(key, **kwargs):
        return i18n.translate(key, current_lang, **kwargs)
    
    return {
        '_': translate,
        'language': current_lang,
        'direction': 'rtl' if current_lang in ['ar', 'he', 'fa'] else 'ltr',
        'translations': i18n.get_all_translations(current_lang)
    }
