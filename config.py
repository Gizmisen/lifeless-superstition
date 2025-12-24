import os
import json
from pathlib import Path

class Config:
    """Конфигурация приложения"""
    
    # Пути
    DATA_FILE = os.getenv('DATA_FILE', 'procurements_cache.json')
    CONFIG_FILE = os.getenv('CONFIG_FILE', 'credentials.json')
    
    # API URLs
    BASE_URL = os.getenv('BASE_URL', "https://qpartners.kz")
    API_BASE_URL = os.getenv('API_BASE_URL', "https://api.qpartners.kz")
    
    # Приложение
    DEBUG = os.getenv('DEBUG', 'False') == 'True'
    PORT = int(os.getenv('PORT', 5001))
    HOST = os.getenv('HOST', '0.0.0.0')
    
    @staticmethod
    def load_cookies():
        """Загружает cookies из конфиг-файла или переменных окружения"""
        config_file = Config.CONFIG_FILE
        
        # Сначала пытаемся загрузить из файла
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('cookies', {})
            except Exception as e:
                print(f"❌ Ошибка загрузки cookies из файла: {e}")
        
        # Если нет файла - берем из переменных окружения
        auth_cookie = os.getenv('AUTH_COOKIE', '')
        if not auth_cookie:
            print("⚠️ AUTH_COOKIE не установлена - используем пустые cookies!")
            return {}
        
        return {
            'i18n_redirected': 'ru',
            '_ga': os.getenv('GA_COOKIE', 'GA1.1.1512509498.1758280468'),
            'auth': auth_cookie,
            '_ga_WCLLT03GTJ': os.getenv('GA_WEB_COOKIE', 'GS2.1.s1763635467$o42$g1$t1763635717$j57$l0$h0')
        }
    
    @staticmethod
    def save_cookies(cookies):
        """Сохраняет cookies в конфиг-файл"""
        try:
            config_file = Config.CONFIG_FILE
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump({'cookies': cookies}, f, ensure_ascii=False, indent=2)
            print(f"✅ Cookies сохранены в {config_file}")
            return True
        except Exception as e:
            print(f"❌ Ошибка сохранения cookies: {e}")
            return False
