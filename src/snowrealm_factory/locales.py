"""Language-first selector and starter messages; not full UI localization."""

LANGUAGES = {
    'en': ('English', 'Choose your language'),
    'zh-TW': ('繁體中文', '選擇使用語言'),
    'zh-CN': ('简体中文', '选择使用语言'),
    'ja': ('日本語', '言語を選択してください'),
    'ko': ('한국어', '사용할 언어를 선택하세요'),
    'es': ('Español', 'Elige tu idioma'),
    'pt': ('Português', 'Escolha seu idioma'),
    'fr': ('Français', 'Choisissez votre langue'),
    'de': ('Deutsch', 'Wählen Sie Ihre Sprache'),
    'id': ('Bahasa Indonesia', 'Pilih bahasa Anda'),
    'vi': ('Tiếng Việt', 'Chọn ngôn ngữ của bạn'),
    'th': ('ภาษาไทย', 'เลือกภาษาของคุณ'),
    'hi': ('हिन्दी', 'अपनी भाषा चुनें'),
    'ar': ('العربية', 'اختر لغتك'),
    'ru': ('Русский', 'Выберите язык'),
}
LOCALIZED_CORE = frozenset({'en', 'zh-TW', 'zh-CN'})


def recommend(hint):
    """A hint never becomes a confirmed preference."""
    if not isinstance(hint, str):
        return 'en'
    value = hint.split('.')[0].split('@')[0].replace('_', '-').lower()
    if value in ('zh', 'zh-hans', 'zh-sg') or value.startswith('zh-hans-'):
        return 'zh-CN'
    if value in ('zh-hant', 'zh-hk', 'zh-mo') or value.startswith('zh-hant-'):
        return 'zh-TW'
    exact = {k.lower(): k for k in LANGUAGES}
    return exact.get(value, exact.get(value.split('-')[0], 'en'))


def selector(hint=None):
    recommended = recommend(hint)
    return {'step': 'SELECT_LANGUAGE', 'recommended': recommended,
            'prompt': LANGUAGES[recommended][1], 'confirmed': False,
            'options': [{'code': code, 'name': name, 'direction': 'rtl' if code == 'ar' else 'ltr',
                         'core_messages': 'LOCALIZED_PRIMARY_UI' if code in LANGUAGES else 'ENGLISH_FALLBACK'}
                        for code, (name, _) in LANGUAGES.items()],
            'production_authorized': False}


def choose(code):
    if not isinstance(code, str) or code not in LANGUAGES:
        raise ValueError('unsupported language')
    return code


def resource_language(code):
    return code if choose(code) in LOCALIZED_CORE else 'en'
