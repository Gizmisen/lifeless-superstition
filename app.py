from flask import Flask, render_template, jsonify, send_file, request
import os
import json
import requests
from datetime import datetime
import time
import re
import zipfile
from io import BytesIO
from urllib.parse import urljoin, unquote, quote
import shutil
import tempfile
import socket
import logging
import base64
from bs4 import BeautifulSoup
import urllib3
from category_normalizer import normalize_category
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import psutil

# Время запуска приложения для uptime
APP_START_TIME = datetime.now()

# Загружаем переменные окружения из .env.contacts
env_file = '/workspaces/codespaces-flask/.env.contacts'
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                key, value = line.split('=', 1)
                os.environ[key] = value
import atexit
import shutil
import socket

# Отключаем предупреждения о SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_FILE = 'procurements_cache.json'
BASE_URL = "https://qpartners.kz"
API_BASE_URL = "https://api.qpartners.kz"

# Статус парсинга для отслеживания
parsing_status = {
    'is_parsing': False,
    'progress': 0,
    'total': 0,
    'current': 0,
    'message': '',
    'start_time': None,
    'estimated_time': 0
}

# Создаем сессию
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
    'Referer': 'https://qpartners.kz/',
    'Origin': 'https://qpartners.kz',
})
session.verify = False

# ==== ТВОИ COOKIES ====
COOKIES = {
    'i18n_redirected': 'ru',
    '_ga': 'GA1.1.1512509498.1758280468',
    '_ga_WCLLT03GTJ': 'GS2.1.s1766545128$o143$g1$t1766545857$j29$l0$h0',
    'auth': '%7B%22authenticated%22%3Atrue%2C%22profile%22%3A%7B%22id%22%3A4762%2C%22first_name%22%3A%22dew%22%2C%22middle_name%22%3A%22sd12d%22%2C%22last_name%22%3A%22dew21%22%2C%22identifier%22%3A%22%22%2C%22email%22%3A%22cederasdiro%40gmail.com%22%2C%22phone%22%3A%2289715120121%22%2C%22created_at%22%3A%2218.12.2025%22%2C%22permissions%22%3A%5B%7B%22id%22%3A3977%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22roles%22%3A%5B%7B%22id%22%3A3%2C%22code%22%3A%22admin%22%2C%22name%22%3A%22%D0%90%D0%B4%D0%BC%D0%B8%D0%BD%D0%B8%D1%81%D1%82%D1%80%D0%B0%D1%82%D0%BE%D1%80%20%D0%BA%D0%BE%D0%BC%D0%BF%D0%B0%D0%BD%D0%B8%D0%B8%22%7D%2C%7B%22id%22%3A4%2C%22code%22%3A%22employee%22%2C%22name%22%3A%22%D0%A1%D0%BE%D1%82%D1%80%D1%83%D0%B4%D0%BD%D0%B8%D0%BA%22%7D%2C%7B%22id%22%3A5%2C%22code%22%3A%22supplier%22%2C%22name%22%3A%22%D0%9F%D0%BE%D1%81%D1%82%D0%B0%D0%B2%D1%89%D0%B8%D0%BA%22%7D%5D%7D%5D%2C%22roles%22%3A%5B%7B%22id%22%3A1%2C%22code%22%3A%22user%22%2C%22name%22%3A%22%D0%9F%D0%BE%D0%BB%D1%8C%D0%B7%D0%BE%D0%B2%D0%B0%D1%82%D0%B5%D0%BB%D1%8C%22%7D%5D%2C%22links%22%3A%5B%5D%2C%22userCompany%22%3A%7B%22id%22%3A4834%2C%22sys_companies_units_id%22%3Anull%2C%22sys_companies_id%22%3A3977%2C%22sys_users_id%22%3A4762%2C%22position%22%3Anull%2C%22created_at%22%3A%222025-12-18T04%3A12%3A55.000000Z%22%2C%22updated_at%22%3A%222025-12-18T04%3A12%3A55.000000Z%22%2C%22deleted_at%22%3Anull%2C%22is_active%22%3A1%7D%7D%2C%22company%22%3A%7B%22id%22%3A3977%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22identifier%22%3A%22571122011%60390%22%2C%22country%22%3A%22%D0%90%D0%9B%D0%90%D0%9D%D0%94%D0%A1%D0%9A%D0%98%D0%95%20%D0%9E%D0%A1%D0%A2%D0%A0%D0%9E%D0%92%D0%90%22%2C%22created_at%22%3A%2218.12.2025%22%2C%22is_customer%22%3Afalse%2C%22is_supplier%22%3Atrue%7D%2C%22token%22%3A%22250659%7CdQzLempffayKfMskki5R3OOfc6wM0HqS44aNL7Ou%22%7D',
    'token': '250659%7CdQzLempffayKfMskki5R3OOfc6wM0HqS44aNL7Ou'
}

def setup_authentication():
    """Настраиваем авторизацию через cookies"""
    try:
        # Добавляем cookies в сессию
        for name, value in COOKIES.items():
            session.cookies.set(name, value, domain='.qpartners.kz')
        
        logger.info("✅ Cookies добавлены в сессию")
        
        # Проверяем авторизацию
        test_url = f"{API_BASE_URL}/api/public/trade/buys"
        response = session.get(test_url, params={"page": 1, "per_page": 1}, timeout=10)
        
        if response.status_code == 200:
            logger.info("✅ Авторизация успешна! API доступен")
            return True
        else:
            logger.error(f"❌ Ошибка авторизации: {response.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Ошибка настройки авторизации: {e}")
        return False



# ========== АВТООБНОВЛЕНИЕ ==========
def auto_refresh_cache():
    """Фоновое обновление кэша закупок каждые 3 часа"""
    global parsing_status
    
    # Проверяем что не идет другой парсинг
    if parsing_status.get('is_parsing'):
        logger.warning("⚠️ Парсинг уже запущен, пропускаем автообновление")
        return
    
    try:
        logger.info("🔄 Начинаем автоматическое обновление реестра...")
        
        # Запускаем парсинг
        new_data = fetch_procurements_from_api(fast_mode=False, max_pages=None)
        
        if new_data:
            save_cache(new_data)
            logger.info(f"✅ Автообновление завершено: загружено {len(new_data)} закупок")
        else:
            logger.warning("⚠️ Автообновление не получило данных")
            
    except Exception as e:
        logger.error(f"❌ Ошибка автообновления: {e}", exc_info=True)
    finally:
        parsing_status['is_parsing'] = False
        parsing_status['message'] = 'Автообновление завершено'

def save_cache(data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ Кэш сохранен: {len(data)} записей")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения кэша: {e}")
        return False

def load_cache():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Поддержка обоих форматов: старый (список) и новый ({"data": список})
                if isinstance(data, dict) and "data" in data:
                    data = data["data"]
                if isinstance(data, list):
                    logger.info(f"✅ Кэш загружен: {len(data)} записей")
                    return data
                else:
                    logger.warning(f"⚠️ Неожиданный формат кэша: {type(data)}")
                    return []
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки кэша: {e}")
    return []

def fetch_categories_from_api():
    """Получаем список категорий из API Кармета"""
    logger.info("🏷️ Загружаем категории из API...")
    categories = []
    
    try:
        setup_authentication()
        
        # Пытаемся получить категории из API
        urls_to_try = [
            f"{API_BASE_URL}/api/public/trade/buys/categories",
            f"{API_BASE_URL}/api/trade/buys/categories",
            f"{API_BASE_URL}/api/categories",
        ]
        
        for api_url in urls_to_try:
            try:
                logger.info(f"📡 Пытаемся: {api_url}")
                response = session.get(api_url, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Проверяем разные форматы ответа
                    if isinstance(data, dict):
                        items = data.get('data', data.get('categories', data.get('items', [])))
                    else:
                        items = data
                    
                    if items:
                        logger.info(f"✅ Получено {len(items)} категорий из {api_url}")
                        
                        for item in items:
                            if isinstance(item, dict):
                                cat_name = item.get('name') or item.get('title') or item.get('text')
                                cat_id = item.get('id')
                                if cat_name:
                                    categories.append({
                                        'id': cat_id,
                                        'name': cat_name,
                                        'icon': '🏷️'
                                    })
                        
                        if categories:
                            logger.info(f"✅ Найдено {len(categories)} категорий")
                            return categories
                            
            except Exception as e:
                logger.info(f"Попытка {api_url} не удалась: {e}")
                continue
        
        # Если прямой API недоступен, парсим из HTML страницы
        logger.info("🔄 API категорий недоступен, пытаемся парсинг HTML...")
        html_response = session.get(f"{BASE_URL}/public/buys", timeout=15)
        if html_response.status_code == 200:
            soup = BeautifulSoup(html_response.content, 'html.parser')
            # Ищем селекты или фильтры с категориями
            category_elements = soup.select('[data-category], .category-filter, .category-btn')
            
            for elem in category_elements:
                cat_name = elem.get_text(strip=True)
                if cat_name and cat_name != 'Все':
                    categories.append({
                        'id': len(categories),
                        'name': cat_name,
                        'icon': '🏷️'
                    })
        
    except Exception as e:
        logger.error(f"❌ Ошибка получения категорий: {e}")
    
    # Если ничего не получилось, возвращаем категории по умолчанию
    if not categories:
        logger.warning("⚠️ Используем категории по умолчанию")
        categories = [
            {'id': 1, 'name': 'Технологические и сырьевые материалы', 'icon': '⚙️'},
            {'id': 2, 'name': 'Вспомогательные и строительные материалы', 'icon': '🏗️'},
            {'id': 3, 'name': 'Запасные части к автотранспорту', 'icon': '🚗'},
            {'id': 4, 'name': 'Работы и услуги', 'icon': '💼'},
            {'id': 5, 'name': 'Прочее', 'icon': '📦'}
        ]
    
    return categories

def fetch_groups_from_api():
    """Получаем список групп товаров из API"""
    logger.info("📂 Загружаем группы товаров из API...")
    groups = []
    
    try:
        setup_authentication()
        
        # Пытаемся получить группы
        urls_to_try = [
            f"{API_BASE_URL}/api/public/trade/buys/groups",
            f"{API_BASE_URL}/api/trade/buys/groups",
            f"{API_BASE_URL}/api/groups",
        ]
        
        for api_url in urls_to_try:
            try:
                logger.info(f"📡 Пытаемся: {api_url}")
                response = session.get(api_url, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if isinstance(data, dict):
                        items = data.get('data', data.get('groups', data.get('items', [])))
                    else:
                        items = data
                    
                    if items:
                        logger.info(f"✅ Получено {len(items)} групп из {api_url}")
                        
                        for item in items:
                            if isinstance(item, dict):
                                group_name = item.get('name') or item.get('title') or item.get('text')
                                group_id = item.get('id')
                                if group_name:
                                    groups.append({
                                        'id': group_id,
                                        'name': group_name,
                                        'icon': '📂'
                                    })
                        
                        if groups:
                            logger.info(f"✅ Найдено {len(groups)} групп")
                            return groups
                            
            except Exception as e:
                logger.info(f"Попытка {api_url} не удалась: {e}")
                continue
        
    except Exception as e:
        logger.error(f"❌ Ошибка получения групп: {e}")
    
    return groups

def fetch_procurement_ids_from_api():
    """Быстро получить только ID и count всех закупок из API без деталей.
    
    Returns:
        set: Множество ID закупок
        int: Общее количество закупок (из мета)
    """
    logger.info("🔍 Получаем список ID закупок из API...")
    
    is_authenticated = setup_authentication()
    if not is_authenticated:
        logger.error("❌ Не удалось авторизоваться для получения ID")
        return set(), 0
    
    all_ids = set()
    page = 1
    per_page = 20
    total_from_api = 0
    
    while True:
        try:
            url = f"{API_BASE_URL}/api/public/trade/buys"
            params = {"page": page, "per_page": per_page}
            response = session.get(url, params=params, timeout=30)
            
            if response.status_code != 200:
                logger.warning(f"❌ Ошибка {response.status_code} при запросе страницы {page} ID")
                break
            
            data = response.json()
            if not data or 'data' not in data or not data['data']:
                logger.info(f"✅ Получено {len(all_ids)} ID закупок")
                break
            
            # Пытаемся получить total из мета
            if total_from_api == 0:
                meta = data.get('meta') or {}
                for key in ['total', 'total_items', 'totalItems', 'total_count', 'count', 'recordsTotal']:
                    candidate = meta.get(key) or data.get(key)
                    if candidate:
                        try:
                            total_from_api = int(candidate)
                            logger.info(f"📊 Всего закупок по API: {total_from_api}")
                            break
                        except Exception:
                            continue
            
            items = data['data']
            for item in items:
                trade_id = item.get('id')
                if trade_id:
                    all_ids.add(str(trade_id))
            
            page += 1
            time.sleep(0.5)  # Уважаем API
            
        except Exception as e:
            logger.error(f"❌ Ошибка при получении ID: {e}")
            break
    
    return all_ids, total_from_api

def delta_sync_procurements():
    """Дельта-синхронизация: удаляет исчезнувшие закупки, парсит только новые.
    
    Returns:
        dict: {'added': int, 'removed': int, 'total': int}
    """
    global parsing_status
    
    logger.info("⚡ Стартуем ДЕЛЬТА-СИНХРОНИЗАЦИЮ...")
    parsing_status['is_parsing'] = True
    parsing_status['progress'] = 0
    parsing_status['message'] = 'Получаю список ID с API...'
    parsing_status['start_time'] = time.time()
    
    # Загружаем текущий кэш
    current_cache = load_cache()
    current_ids = {str(p.get('id')) for p in current_cache if p.get('id')}
    logger.info(f"📦 В кэше: {len(current_ids)} закупок")
    
    # Получаем ID с API
    api_ids, total_from_api = fetch_procurement_ids_from_api()
    logger.info(f"🌐 На API: {len(api_ids)} закупок")
    
    # Определяем добавленные и удалённые
    to_remove = current_ids - api_ids  # Есть в кэше, но нет на API
    to_add = api_ids - current_ids     # Нет в кэше, но есть на API
    
    logger.info(f"🗑️  Удалять: {len(to_remove)} закупок")
    logger.info(f"➕ Добавлять: {len(to_add)} закупок")
    
    # Удаляем исчезнувшие
    if to_remove:
        parsing_status['message'] = f'Удаляю {len(to_remove)} исчезнувших закупок...'
        current_cache = [p for p in current_cache if str(p.get('id')) not in to_remove]
        logger.info(f"✅ Удалены {len(to_remove)} закупок")
    
    # Парсим только новые
    if to_add:
        parsing_status['message'] = f'Парсю {len(to_add)} новых закупок...'
        logger.info(f"📥 Парсим {len(to_add)} новых закупок...")
        
        # Модифицируем fetch_procurements_from_api для режима "только новые"
        new_procurements = fetch_procurements_from_api(fast_mode=False, only_ids=list(to_add))
        
        if new_procurements:
            # ⭐ Добавляем в НАЧАЛО, так новые закупки видны первыми
            current_cache = new_procurements + current_cache
            logger.info(f"✅ Добавлены {len(new_procurements)} новых закупок в начало")
    
    # Сохраняем
    save_cache(current_cache)
    
    parsing_status['is_parsing'] = False
    parsing_status['progress'] = 100
    parsing_status['message'] = f'✅ Синх: добавлено {len(to_add)}, удалено {len(to_remove)}'
    parsing_status['total'] = len(current_cache)
    parsing_status['current'] = len(current_cache)
    
    logger.info(f"✅ ДЕЛЬТА-СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА: +{len(to_add)} -{len(to_remove)}")
    
    return {
        'added': len(to_add),
        'removed': len(to_remove),
        'total': len(current_cache)
    }

def fetch_procurements_from_api(fast_mode=False, max_pages=None, only_ids=None):
    """Получаем данные закупок через API с авторизацией
    
    Args:
        fast_mode (bool): Если True, пропускает получение документов и полных деталей
        max_pages (int): Максимум страниц для парсинга (None = все)
    """
    global parsing_status
    
    logger.info("🚀 Загружаем данные через API...")
    if fast_mode:
        logger.info("⚡ БЫСТРЫЙ РЕЖИМ ВКЛЮЧЕН - документы не будут загружены")
    
    parsing_status['is_parsing'] = True
    parsing_status['progress'] = 0
    parsing_status['message'] = 'Инициализация парсинга...'
    parsing_status['start_time'] = time.time()
    
    # Настраиваем авторизацию
    is_authenticated = setup_authentication()
    
    if not is_authenticated:
        logger.error("❌ Не удалось авторизоваться. Проверь cookies.")
        parsing_status['is_parsing'] = False
        return []
    
    all_data = []
    page = 1
    per_page = 20
    total_items_processed = 0
    total_from_api = None  # Стараемся узнать общий объём из ответа API, чтобы прогресс доходил до 100%

    while True:
        # Проверяем лимит страниц
        if max_pages and page > max_pages:
            logger.info(f"📊 Достигнут лимит страниц: {max_pages}")
            break
        
        try:
            url = f"{API_BASE_URL}/api/public/trade/buys"
            params = {"page": page, "per_page": per_page}
            
            logger.info(f"📄 Запрашиваем страницу {page}...")
            response = session.get(url, params=params, timeout=30)
            
            if response.status_code == 401:
                logger.error("❌ Ошибка 401 - Требуется авторизация!")
                break
            elif response.status_code != 200:
                logger.error(f"❌ Ошибка {response.status_code} при запросе страницы {page}")
                break
            
            data = response.json()
            if not data or 'data' not in data or not data['data']:
                logger.info("📭 Больше нет данных")
                break

            # Пытаемся вычислить общий объём закупок из мета-информации API
            if total_from_api is None and isinstance(data, dict):
                meta = data.get('meta') or {}
                # Популярные ключи total
                for key in ['total', 'total_items', 'totalItems', 'total_count', 'count', 'recordsTotal']:
                    candidate = meta.get(key) or data.get(key)
                    if candidate:
                        try:
                            total_from_api = int(candidate)
                            logger.info(f"📊 Всего закупок по API: {total_from_api}")
                            break
                        except Exception:
                            continue
            
            items = data['data']
            logger.info(f"✅ Страница {page}: {len(items)} закупок")
            
            for item in items:
                try:
                    trade_id = item.get('id', '')
                    
                    # Если режим only_ids: пропускаем ID, которые не нужны
                    if only_ids and str(trade_id) not in only_ids:
                        continue
                    
                    logger.info(f"🔍 Обрабатываем закупку {trade_id}...")
                    
                    # Обновляем статус парсинга
                    total_items_processed += 1
                    parsing_status['current'] = total_items_processed

                    # Определяем denominator для прогресса: сначала берём total из API, иначе оцениваем по страницам
                    if total_from_api:
                        parsing_status['total'] = total_from_api
                    else:
                        # приблизительная оценка: текущая страница * per_page
                        approx_total = max(parsing_status.get('total', 0), page * per_page)
                        parsing_status['total'] = approx_total

                    if parsing_status['total'] > 0:
                        # Пока идёт парсинг держим максимум на 99, финализируем 100 в конце
                        raw_progress = int((total_items_processed / parsing_status['total']) * 100)
                        parsing_status['progress'] = min(raw_progress, 99)

                    parsing_status['message'] = f'Обработка закупки {trade_id}... ({total_items_processed} из ~{parsing_status["total"]})'
                    
                    # В БЫСТРОМ РЕЖИМЕ пропускаем документы и полные детали
                    if fast_mode:
                        documents = []
                        full_details = {}
                        logger.info(f"⚡ Быстрый режим: пропускаем документы для {trade_id}")
                    else:
                        # Получаем документы с авторизацией - КАЖДУЮ ЗАКУПКУ ОТДЕЛЬНО!
                        documents = fetch_documents_for_procurement_authenticated(trade_id)
                        
                        # Получаем полные детали со страницы
                        full_details = fetch_procurement_full_details(trade_id)
                    
                    # Используем даты с публичной страницы, если они найдены
                    sd = full_details.get('start_date') if isinstance(full_details, dict) and full_details.get('start_date') else parse_and_format_date(item.get('start_date', ''))
                    ed = full_details.get('end_date') if isinstance(full_details, dict) and full_details.get('end_date') else parse_and_format_date(item.get('end_date', ''))

                    # Гарантируем, что даты - это строки, а не None
                    sd = sd if sd and str(sd) != 'None' else ''
                    ed = ed if ed and str(ed) != 'None' else ''
                    # Получаем категорию и группу из API или полных деталей
                    category = ''
                    group = ''
                    if item.get('category'):
                        if isinstance(item['category'], dict):
                            category = item['category'].get('name', '')
                            # Пытаемся достать родителя как группу
                            parent = item['category'].get('parent') if isinstance(item['category'], dict) else None
                            if isinstance(parent, dict):
                                group = parent.get('name', '') or parent.get('title', '')
                        else:
                            category = str(item['category'])
                    
                    if (not category or not group) and isinstance(full_details, dict):
                        if full_details.get('category'):
                            if isinstance(full_details['category'], dict):
                                category = full_details['category'].get('name', '')
                            else:
                                category = str(full_details['category'])
                        if full_details.get('group') and not group:
                            group = str(full_details.get('group'))
                    
                    if not category:
                        category = 'Прочее'
                    if not group:
                        group = 'Не указана'

                    procurement = {
                        "id": str(trade_id),
                        "number": item.get("code", item.get("number", "")),
                        "title": item.get("name", ""),
                        "amount": item.get("amount", ""),
                        "method": item.get("method", {}).get("name", "") if isinstance(item.get("method"), dict) else "",
                        "start_date": sd,
                        "end_date": ed,
                        "status": item.get("status", {}).get("name", "") if isinstance(item.get("status"), dict) else "",
                        "link": f"{BASE_URL}/public/buys/show/{trade_id}",
                        "organizer": item.get("organizer", {}).get("name", "АО QARMET") if isinstance(item.get("organizer"), dict) else "АО QARMET",
                        "category": normalize_category(category),
                        "group": group,
                        "description": item.get("description", ""),
                        "full_details": full_details,  # Новые подробные данные
                        "documents": documents,  # РЕАЛЬНЫЕ документы для ЭТОЙ закупки
                        "raw_amount": extract_numeric_amount(item.get("amount", ""))
                    }
                    all_data.append(procurement)
                    
                    logger.info(f"✅ Закупка {trade_id} обработана, документов: {len(documents)}")
                    
                    # В быстром режиме задержка меньше (0.1s), иначе 0.5s для защиты API
                    delay = 0.1 if fast_mode else 0.5
                    time.sleep(delay)
                    
                except Exception as e:
                    logger.error(f"❌ Ошибка обработки закупки: {e}")
                    continue

            page += 1
            # В быстром режиме меньше ждём между страницами
            page_delay = 0.1 if fast_mode else 0.5
            time.sleep(page_delay)

        except Exception as e:
            logger.error(f"❌ Ошибка при запросе страницы {page}: {e}")
            break
    
    logger.info(f"🎉 Всего закупок: {len(all_data)}")

    # Завершаем прогресс: 100% и итоговые цифры, чтобы полоса дошла до конца
    parsing_status['current'] = total_items_processed
    parsing_status['total'] = total_from_api or total_items_processed
    parsing_status['progress'] = 100 if parsing_status['total'] else 0
    parsing_status['message'] = '✅ Парсинг завершён, сохраняем кэш'
    
    # ⚠️ НЕ сбрасываем parsing_status['is_parsing'] здесь!
    # Это сделает finally блок в /refresh (избегаем race condition)
    
    return all_data

def fetch_documents_for_procurement_authenticated(trade_id):
    """Получаем реальные документы для конкретной закупки через правильный API эндпойнт"""
    documents = []
    
    # ✅ ГЛАВНЫЙ ЭНДПОЙНТ - `/api/public/trade/buys/{ID}/files` возвращает файлы с прямыми URL
    try:
        files_url = f"{API_BASE_URL}/api/public/trade/buys/{trade_id}/files"
        logger.info(f"📄 Получаем файлы закупки {trade_id} из {files_url}...")
        response = session.get(files_url, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success') and data.get('data'):
                files_list = data['data']
                logger.info(f"✅ API вернул {len(files_list)} файлов")
                
                for file_data in files_list:
                    try:
                        doc = {
                            'id': f"file_{file_data.get('id', '')}",
                            'name': file_data.get('name', 'Документ без имени'),
                            'url': file_data.get('url', ''),
                            'download_url': file_data.get('url', ''),  # URL с подписью готов к скачиванию
                            'type': get_file_type(file_data.get('name', '')),
                            'icon': get_file_icon(file_data.get('name', '')),
                            'size': file_data.get('size', ''),
                            'mime': file_data.get('mime', ''),
                            'source': 'api_files',
                            'real_document': True
                        }
                        documents.append(doc)
                        logger.info(f"✅ Добавлен документ: {doc['name']}")
                    except Exception as e:
                        logger.error(f"❌ Ошибка при обработке файла: {e}")
                        continue
            else:
                logger.info(f"ℹ️ API вернул пустой список файлов")
        
        elif response.status_code == 404:
            logger.warning(f"⚠️ Файлы для {trade_id} не найдены (404)")
        else:
            logger.error(f"❌ Ошибка при получении файлов {trade_id}: статус {response.status_code}")
                
    except Exception as e:
        logger.error(f"❌ Ошибка получения файлов через API: {e}")
    
    # Если файлы не найдены - пробуем парсинг публичной страницы
    if len(documents) == 0:
        logger.info(f"🔄 Файлов не найдено, пробуем парсинг публичной страницы...")
        try:
            public_docs = fetch_documents_from_public_page(trade_id)
            documents.extend(public_docs)
            if public_docs:
                logger.info(f"✅ Публичная страница: найдено {len(public_docs)} документов")
        except Exception as e:
            logger.info(f"Ошибка парсинга публичной страницы: {e}")
    
    # 追加: добавляем файлы лотов (ТЗ) как отдельные документы
    try:
        lots = fetch_procurement_lots(trade_id)
        lot_docs = []
        for lot in lots:
            for lf in lot.get('files', []) or []:
                # гарантируем обязательные поля и человекочитаемое имя
                name = lf.get('name') or f"Техническое задание (лот {lot.get('name') or lot.get('id')})"
                href = lf.get('download_url') or lf.get('url')
                if not href:
                    continue
                lot_docs.append({
                    'id': lf.get('id') or f"lotfile_{lot.get('id')}",
                    'name': name,
                    'url': href,
                    'download_url': href,
                    'type': get_file_type(name),
                    'icon': get_file_icon(name),
                    'size': lf.get('size', ''),
                    'mime': lf.get('mime', ''),
                    'source': 'lot',
                    'real_document': True
                })
        if lot_docs:
            documents.extend(lot_docs)
    except Exception as e:
        logger.info(f"Ошибка при добавлении файлов лотов: {e}")

    # Убираем дубли по download_url
    unique_docs = {}
    for d in documents:
        k = d.get('download_url') or d.get('url')
        if k and k not in unique_docs:
            unique_docs[k] = d
    documents = list(unique_docs.values())

    # Итоговый лог
    if len(documents) == 0:
        logger.info(f"📭 Для закупки {trade_id} документов не найдено")
    else:
        logger.info(f"🎉 Всего найдено {len(documents)} документов для {trade_id}")
    
    return documents


def parse_and_format_date(raw):
    """Парсинг даты с поддержкой разных форматов. Возвращает строку 'DD.MM.YYYY' или 'DD.MM.YYYY HH:MM' либо None."""
    if not raw:
        return None
    raw = str(raw).strip()

    # Если уже похожа на DD.MM.YYYY или DD.MM.YYYY HH:MM
    if re.match(r'^\d{1,2}\.\d{1,2}\.\d{4}(?:\s+\d{1,2}:\d{2})?$', raw):
        # Нормализуем: 1. добавим ведущие нули
        try:
            parts = raw.split()
            dparts = parts[0].split('.')
            day = int(dparts[0]); month = int(dparts[1]); year = int(dparts[2])
            if len(parts) > 1:
                t = parts[1]
                hh, mm = map(int, t.split(':')[:2])
                dt = datetime(year, month, day, hh, mm)
                return dt.strftime('%d.%m.%Y %H:%M')
            dt = datetime(year, month, day)
            return dt.strftime('%d.%m.%Y')
        except Exception:
            pass

    # Список форматов для пробования (fmt, has_time)
    formats_to_try = [
        ("%Y-%m-%dT%H:%M:%S.%fZ", True),
        ("%Y-%m-%dT%H:%M:%SZ", True),
        ("%Y-%m-%dT%H:%M:%S", True),
        ("%Y-%m-%d %H:%M:%S", True),
        ("%Y-%m-%d %H:%M", True),
        ("%Y-%m-%d", False),

        ("%d.%m.%Y %H:%M:%S", True),
        ("%d.%m.%Y %H:%M", True),
        ("%d.%m.%Y", False),

        ("%d/%m/%Y %H:%M:%S", True),
        ("%d/%m/%Y %H:%M", True),
        ("%d/%m/%Y", False),

        ("%m/%d/%Y %H:%M:%S", True),
        ("%m/%d/%Y %H:%M", True),
        ("%m/%d/%Y", False),
    ]

    for fmt, has_time in formats_to_try:
        try:
            dt = datetime.strptime(raw, fmt)
            return dt.strftime('%d.%m.%Y %H:%M') if has_time else dt.strftime('%d.%m.%Y')
        except Exception:
            continue

    # Регексп-паттерны — извлекаем кусочки и парсим вручную
    date_patterns = [
        # ISO-like with time: 2025-12-10T13:59:22Z or 2025-12-10 13:59:22
        r'(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?)',
        # DD.MM.YYYY HH:MM:SS или DD-MM-YYYY HH:MM
        r'(\d{1,2}[.\-/]\d{1,2}[.\-/]\d{4}(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?)',
        # "12 января 2025 13:59"
        r'(\d{1,2}\s+[а-яА-ЯёЁ]+\s+\d{4}(?:\s+\d{1,2}:\d{2})?)'
    ]

    for pat in date_patterns:
        m = re.search(pat, raw, re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            # рекурсивно попытаться преобразовать
            parsed = parse_and_format_date(candidate) if candidate != raw else None
            if parsed:
                return parsed

    # Попытка распарсить "12 января 2025" (русские месяцы)
    m2 = re.search(r'(\d{1,2})\s+([а-яА-ЯёЁ\-]+)\s+(\d{4})(?:\s+(\d{1,2}:\d{2}))?', raw)
    if m2:
        day = int(m2.group(1))
        month_name = m2.group(2).lower()
        year = int(m2.group(3))
        time_part = m2.group(4)
        months = {
            'января':1,'февраля':2,'марта':3,'апреля':4,'мая':5,'июня':6,
            'июля':7,'августа':8,'сентября':9,'октября':10,'ноября':11,'декабря':12,
            'янв':1,'фев':2,'мар':3,'апр':4,'май':5,'июн':6,'июл':7,'авг':8,'сен':9,'окт':10,'ноя':11,'дек':12
        }
        mval = months.get(month_name)
        if mval:
            try:
                if time_part:
                    hh, mm = map(int, time_part.split(':')[:2])
                    dt = datetime(year, mval, day, hh, mm)
                    return dt.strftime('%d.%m.%Y %H:%M')
                dt = datetime(year, mval, day)
                return dt.strftime('%d.%m.%Y')
            except Exception:
                pass

    return None


def fetch_procurement_full_details(trade_id):
    """Получаем полную информацию о закупке со страницы qpartners.kz - сначала из API, затем из HTML."""
    try:
        page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
        logger.info(f"🔍 Получаем полные детали закупки {trade_id}...")

        # Попытка авторизации (если требуется)
        try:
            setup_authentication()
        except Exception:
            logger.info("setup_authentication() не сработал или не нужен")

        # Запрос публичной страницы
        response = session.get(page_url, timeout=15)
        if response.status_code != 200:
            logger.info(f"Страница {trade_id} вернула {response.status_code}")
        soup = BeautifulSoup(response.text if response.status_code == 200 else "", 'html.parser')
        details = {}

        # 1) Сначала пробуем извлечь из API (если доступен)
        try:
            api_url = f"{API_BASE_URL}/api/public/trade/buys/{trade_id}"
            api_response = session.get(api_url, timeout=10)
            if api_response.status_code == 200:
                api_data = api_response.json()
                if isinstance(api_data, dict) and 'data' in api_data:
                    api_data = api_data['data']
                if isinstance(api_data, dict):
                    start_date_keys = ['started_at', 'start_date', 'date_start', 'starts_at', 'created_at']
                    end_date_keys = ['closed_at', 'end_date', 'date_end', 'ends_at', 'expires_at']
                    for key in start_date_keys:
                        if api_data.get(key):
                            parsed = parse_and_format_date(api_data.get(key))
                            if parsed and not details.get('start_date'):
                                details['start_date'] = parsed
                                logger.info(f"✅ API start_date из {key}: {parsed}")
                                break
                    for key in end_date_keys:
                        if api_data.get(key):
                            parsed = parse_and_format_date(api_data.get(key))
                            if parsed and not details.get('end_date'):
                                details['end_date'] = parsed
                                logger.info(f"✅ API end_date из {key}: {parsed}")
                                break
                    details.setdefault('title', api_data.get('name') or api_data.get('title') or api_data.get('description'))
                    details.setdefault('number', api_data.get('code') or str(api_data.get('id') or ''))
                    details.setdefault('description', api_data.get('description') or '')
                    if api_data.get('customer'):
                        if isinstance(api_data['customer'], dict):
                            details.setdefault('organizer', api_data['customer'].get('name') or api_data['customer'].get('company_name'))
                        else:
                            details.setdefault('organizer', str(api_data.get('customer')))
                    # Категория и группа из API, если есть
                    try:
                        cat_obj = api_data.get('category') or api_data.get('ref_submissions_category')
                        if isinstance(cat_obj, dict):
                            cat_name = cat_obj.get('name') or cat_obj.get('title')
                            if cat_name:
                                details['category'] = cat_name
                            parent = cat_obj.get('parent')
                            if isinstance(parent, dict):
                                grp_name = parent.get('name') or parent.get('title')
                                if grp_name:
                                    details['group'] = grp_name
                        # Иногда приходит только id — пробуем подцепить из inferred_category_map.json
                        if not details.get('category'):
                            cat_id = api_data.get('ref_submissions_categories_id') or api_data.get('category_id')
                            if cat_id:
                                try:
                                    with open('inferred_category_map.json', 'r', encoding='utf-8') as f:
                                        cat_map = json.load(f)
                                    if isinstance(cat_map, dict) and str(cat_id) in cat_map:
                                        info = cat_map[str(cat_id)]
                                        details['category'] = info.get('final_name') or info.get('name')
                                        # Для группы используем parent_name если есть
                                        details['group'] = info.get('parent_name') or details.get('group')
                                except Exception as _:
                                    pass
                    except Exception as _:
                        pass
                    details['api_raw_data'] = api_data
        except Exception as e:
            logger.info(f"Ошибка при запросе API для {trade_id}: {e}")

        # 2) Агрессивный поиск дат в HTML
        all_text = response.text if response.status_code == 200 else ""
        date_patterns = [
            r'Дата начала[^<>\n]*?(\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{2,4}(?:\s+\d{1,2}:\d{1,2}(?::\d{1,2})?)?)',
            r'Дата окончания[^<>\n]*?(\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{2,4}(?:\s+\d{1,2}:\d{1,2}(?::\d{1,2})?)?)',
            r'Начало:[^<>\n]*?(\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{2,4}(?:\s+\d{1,2}:\d{1,2})?)',
            r'Окончание:[^<>\n]*?(\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{2,4}(?:\s+\d{1,2}:\d{1,2})?)',
            r'(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)',
            r'(\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{4}(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?)',
        ]
        found_dates = []
        for pat in date_patterns:
            for m in re.findall(pat, all_text, re.IGNORECASE):
                candidate = m[0] if isinstance(m, tuple) else m
                candidate = str(candidate).strip()
                if candidate and len(candidate) > 5:
                    parsed = parse_and_format_date(candidate)
                    if parsed and parsed not in found_dates:
                        found_dates.append(parsed)
        logger.info(f"📅 Найдено в HTML {len(found_dates)} дат: {found_dates}")

        if len(found_dates) >= 2:
            sorted_dates = sorted(found_dates)
            details.setdefault('start_date', sorted_dates[0])
            details.setdefault('end_date', sorted_dates[-1])
        elif len(found_dates) == 1:
            details.setdefault('start_date', found_dates[0])

        # 3) Поиск в input-атрибутах и data-атрибутах
        try:
            for input_tag in soup.find_all('input'):
                input_value = input_tag.get('value') or ''
                input_name = (input_tag.get('name') or '').lower()
                input_type = (input_tag.get('type') or '').lower()
                if input_value:
                    parsed = parse_and_format_date(input_value)
                    if parsed:
                        if 'start' in input_name or 'begin' in input_name:
                            details.setdefault('start_date', parsed)
                        elif 'end' in input_name or 'close' in input_name or 'finish' in input_name:
                            details.setdefault('end_date', parsed)
                        elif input_type in ['date', 'datetime', 'datetime-local']:
                            details.setdefault('start_date', parsed)
                            details.setdefault('end_date', parsed)
            for tag in soup.find_all(attrs=True):
                for attr_name, attr_value in tag.attrs.items():
                    if isinstance(attr_value, str) and any(k in attr_name.lower() for k in ['date', 'time']):
                        parsed = parse_and_format_date(attr_value)
                        if parsed:
                            if 'start' in attr_name.lower():
                                details.setdefault('start_date', parsed)
                            elif 'end' in attr_name.lower():
                                details.setdefault('end_date', parsed)
        except Exception as e:
            logger.info(f"Ошибка при поиске дат в атрибутах для {trade_id}: {e}")

        # 4) Остальная информация
        title_elem = soup.find('h1') or soup.find('h2') or soup.find('h3')
        if title_elem and not details.get('title'):
            details['title'] = title_elem.get_text(strip=True)

        try:
            number_pattern = r'Номер:\s*([^\s<>\n]+)'
            m = re.search(number_pattern, all_text)
            if m and not details.get('number'):
                details['number'] = m.group(1).strip()

            organizer_pattern = r'Организатор:\s*([^<\n]+)'
            m = re.search(organizer_pattern, all_text)
            if m and not details.get('organizer'):
                details['organizer'] = m.group(1).strip()

            amount_pattern = r'Сумма:\s*([^<\n]+)'
            m = re.search(amount_pattern, all_text)
            if m and not details.get('amount'):
                details['amount'] = m.group(1).strip()

            method_pattern = r'Метод:\s*([^<\n]+)'
            m = re.search(method_pattern, all_text)
            if m and not details.get('method'):
                details['method'] = m.group(1).strip()

            status_pattern = r'Статус:\s*([^<\n]+)'
            m = re.search(status_pattern, all_text)
            if m and not details.get('status'):
                details['status'] = m.group(1).strip()
        except Exception:
            pass
        # 5) Группа и Категория с публичной страницы (HTML)
        try:
            def _extract_field(label_text: str) -> str:
                # Ищем тег-ярлык с нужным текстом, затем берём ближайший input/select/значение
                label_tag = None
                for tag in soup.find_all(['label', 'div', 'span', 'strong', 'b', 'p']):
                    txt = tag.get_text(strip=True)
                    if not txt:
                        continue
                    if re.fullmatch(rf"\s*{re.escape(label_text)}\s*", txt, flags=re.IGNORECASE) or (
                        label_text.lower() in txt.lower() and len(txt) <= len(label_text) + 4
                    ):
                        label_tag = tag
                        break
                if not label_tag:
                    return ''
                # кандидаты-значения рядом/ниже
                candidates = []
                for el in label_tag.find_all_next(['input', 'select', 'div', 'span'], limit=12):
                    # Останавливаемся, если встретили следующий ярлык другого поля формы
                    t = el.get_text(" ", strip=True)
                    val = el.get('value') or t
                    if val:
                        candidates.append(val)
                    if any(x in (t or '').lower() for x in ['организатор', 'статус', 'метод', 'заказчик', 'документ']):
                        break
                # Берём первый осмысленный вариант
                for c in candidates:
                    c = c.strip()
                    if c and c.lower() not in [label_text.lower(), 'не указана', 'не указан', '']:  # отсекаем пустое
                        return c
                return ''

            # Если из API не получили, пробуем HTML
            if not details.get('group'):
                grp = _extract_field('Группа')
                if grp:
                    details['group'] = grp
            if not details.get('category'):
                cat = _extract_field('Категория')
                if cat:
                    details['category'] = cat
        except Exception:
            pass
        # 6) Таблицы
        tables = soup.find_all('table')
        tables_info = "Файлы отсутствуют"
        if tables:
            table_info = []
            for table in tables[:3]:
                rows = table.find_all('tr')
                if len(rows) > 1:
                    for row in rows[1:]:
                        cells = [c.get_text(strip=True) for c in row.find_all(['td', 'th'])]
                        if any(cells):
                            table_info.append(' | '.join(cells))
            if table_info:
                tables_info = '\n'.join(table_info[:20])
        details['tables_info'] = tables_info

        # 7) Контакты: извлекаем из секции "Контакты для связи" (требует браузера!)
        contacts = {}
        contact_found = False
        
        # МЕТОД 1: Selenium - браузер (нужна авторизация!)
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.common.by import By
            import time as sleep_time
            
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36")
            
            # Таймаут 30 сек
            try:
                driver = webdriver.Chrome(options=chrome_options)
            except Exception:
                try:
                    from webdriver_manager.chrome import ChromeDriverManager
                    driver = webdriver.Chrome(ChromeDriverManager().install(), options=chrome_options)
                except Exception as _:
                    raise
            driver.set_page_load_timeout(30)
            driver.set_script_timeout(30)
            
            # Переходим на домен для установки cookies/localStorage
            driver.get("https://qpartners.kz/")

            # Получаем cookies из env или используем defaults
            auth_cookie = os.getenv('AUTH_COOKIE', '')
            token_cookie = os.getenv('TOKEN_COOKIE', '')

            # В qpartners фронт опирается на localStorage ('auth', 'token'), поэтому прогреваем и его
            try:
                if auth_cookie:
                    driver.execute_script("window.localStorage.setItem('auth', arguments[0]);", auth_cookie)
                if token_cookie:
                    driver.execute_script("window.localStorage.setItem('token', arguments[0]);", token_cookie)
                logger.info("✅ LocalStorage прогрет для Selenium")
            except Exception as e:
                logger.info(f"⚠️ Не удалось установить localStorage: {e}")

            if auth_cookie and token_cookie:
                try:
                    driver.add_cookie({"name": "auth", "value": auth_cookie, "domain": "qpartners.kz"})
                    driver.add_cookie({"name": "token", "value": token_cookie, "domain": "qpartners.kz"})
                    logger.info("✅ Cookies добавлены для Selenium")
                except Exception as e:
                    logger.info(f"⚠️ Не удалось добавить cookies: {e}")
            
            # Загружаем страницу с контактами
            driver.get(f"https://qpartners.kz/public/buys/show/{trade_id}")
            sleep_time.sleep(8)  # Ждём загрузки AJAX/SPA
            
            html = driver.page_source
            soup_selenium = BeautifulSoup(html, 'html.parser')
            
            # Ищем контакты в отрендеренном HTML
            contact_header = soup_selenium.find(['h4', 'h3', 'h5'], string=re.compile(r'Контакты для связи', re.IGNORECASE))
            
            if contact_header:
                logger.info("✅ Найден заголовок 'Контакты для связи' (Selenium)")
                
                # Поднимаемся до ближайшего контейнера DIV вокруг заголовка
                container = contact_header
                for _ in range(6):
                    if not container:
                        break
                    if container.name == 'div':
                        break
                    container = container.parent
                if not container:
                    container = contact_header.find_parent('div') or contact_header.parent

                # Текст контактов (с пробелами между узлами)
                block_text = container.get_text(" ", strip=True) if container else ''

                # Имя — сначала попытка по p.font-normal.mb-3, затем — капс-имя из 2-3 слов
                name_tag = contact_header.find_next('p', class_=re.compile(r'font-normal.*mb-3'))
                contact_name = name_tag.get_text(strip=True) if name_tag else ''
                if not contact_name:
                    m_name = re.search(r'([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?)', block_text)
                    contact_name = m_name.group(1).strip() if m_name else 'Не указано'

                # Email — строгая выборка
                email_match = re.search(r'(?:Эл\.?\s*почта|Email|E-mail)[:\s]*([\w\.\-]+@[\w\.\-]+\.\w+)', block_text, re.IGNORECASE)
                email = email_match.group(1).strip() if email_match else 'Не указан'

                # Универсальный поиск телефона с нормализацией
                def _normalize_phone(p: str) -> str:
                    if not p:
                        return 'Не указан'
                    digits = re.sub(r'[^\d\+]', '', p)
                    if digits.startswith('8') and len(digits) == 11:
                        digits = '+7' + digits[1:]
                    elif digits.startswith('7') and len(digits) == 11:
                        digits = '+7' + digits[1:]
                    elif not digits.startswith('+7') and len(digits) == 10:
                        digits = '+7' + digits
                    if digits.startswith('+7') and len(digits) == 12:
                        return f"+7 ({digits[2:5]}) {digits[5:8]}-{digits[8:10]}-{digits[10:12]}"
                    return p.strip()

                phone = 'Не указан'
                # 1) По метке "Телефон:"
                m_phone = re.search(r'(?:Телефон|Тел)[:\s]*([+\d\s\-\(\)]+)', block_text, re.IGNORECASE)
                if m_phone:
                    phone = _normalize_phone(m_phone.group(1))
                else:
                    # 2) Любой телефоноподобный шаблон (как на скрине)
                    m_any = re.search(r'(?:\+7|8)\s*[\(\s]?\d{3,4}[\)\s-]*\d{2,3}[\s-]*\d{2}[\s-]*\d{2}', block_text)
                    if m_any:
                        phone = _normalize_phone(m_any.group(0))

                contacts = {'name': contact_name or 'Не указано', 'email': email, 'phone': phone}
                contact_found = True
                logger.info(f"✅ Контакты (Selenium): {contact_name}, {email}, {phone}")
            
            driver.quit()
            
        except Exception as e:
            logger.info(f"⚠️ Selenium ошибка: {e}")
            if 'driver' in locals():
                try:
                    driver.quit()
                except:
                    pass
        
        # МЕТОД 2: Regex - если BeautifulSoup не сработал
        if not contact_found:
            contact_section = ""
            contact_block_patterns = [
                r'Контакты для связи.*?(?=Контакты площадки|Ссылки|Дополнительная информация|<footer|$)',
                r'Дополнительная информация.*?Контактное лицо.*?Телефон[:\s]*[^\<]+',
                r'<div[^>]*class="[^"]*contact[^"]*"[^>]*>.*?</div>'
            ]
            
            for pattern in contact_block_patterns:
                match = re.search(pattern, all_text, re.IGNORECASE | re.DOTALL)
                if match:
                    contact_section = match.group(0)
                    logger.info(f"📋 Найдена секция контактов ({len(contact_section)} символов)")
                    break
            
            if not contact_section:
                contact_section = all_text
                logger.info("⚠️ Специфическая секция контактов не найдена, ищем по всей странице")
        
            # Паттерны для извлечения контактов
            contact_patterns = [
                # Паттерн 1: Контактное лицо + Email + Телефон (с переносами строк)
                r'Контактное лицо[:\s]*([А-ЯЁ][А-ЯЁа-яё\s\-]+?)(?:\s*<br|</div|</p|\n).*?(?:Эл\.\s*почта|Email|E-mail)[:\s]*([\w\.\-]+@[\w\.\-]+\.\w+).*?(?:Телефон|Тел)[:\s]*([+\d\s\(\)\-]{8,})',
                # Паттерн 2: Имя в теге, затем email и телефон
                r'<[^>]*>([А-ЯЁ][А-ЯЁа-яё]+\s+[А-ЯЁ][А-ЯЁа-яё]+(?:\s+[А-ЯЁ][А-ЯЁа-яё]+)?)</[^>]*>.*?([\w\.\-]+@[\w\.\-]+\.\w+).*?(?:Телефон|Тел)[:\s]*([+\d\s\(\)\-]{8,})',
                # Паттерн 3: Простой поиск - ИМЯ, email, телефон (порядок важен)
                r'([А-ЯЁ][А-ЯЁа-яё]+\s+[А-ЯЁ][А-ЯЁа-яё]+)\s*.*?([\w\.\-]+@[\w\.\-]+\.\w+)\s*.*?(?:Телефон|Тел)[:\s]*([+\d\s\(\)\-]{8,})',
            ]
            
            for pattern in contact_patterns:
                matches = re.findall(pattern, contact_section, re.IGNORECASE | re.DOTALL)
                for match in matches:
                    if len(match) >= 3:
                        name = match[0].strip()
                        email = match[1].strip()
                        phone = match[2].strip()
                        
                        # Очистка имени от HTML тегов
                        name = re.sub(r'<[^>]+>', '', name)
                        name = re.sub(r'\s+', ' ', name).strip()
                        
                        # Валидация и очистка email
                        if '@' in email and '.' in email.split('@')[1]:
                            # Очистка номера телефона
                            if phone:
                                # Удаляем все кроме цифр и '+'
                                clean_phone = re.sub(r'[^\d\+]', '', phone)
                                # Нормализуем формат (8 -> +7, 7 -> +7)
                                if clean_phone.startswith('8') and len(clean_phone) == 11:
                                    clean_phone = '+7' + clean_phone[1:]
                                elif clean_phone.startswith('7') and len(clean_phone) == 11:
                                    clean_phone = '+7' + clean_phone[1:]
                                elif not clean_phone.startswith('+7') and len(clean_phone) == 10:
                                    clean_phone = '+7' + clean_phone
                                
                                # Форматируем: +7 (XXX) XXX-XX-XX
                                if clean_phone.startswith('+7') and len(clean_phone) == 12:
                                    phone = f"+7 ({clean_phone[2:5]}) {clean_phone[5:8]}-{clean_phone[8:10]}-{clean_phone[10:12]}"
                                else:
                                    phone = clean_phone
                            
                            contacts = {
                                'name': name or 'Не указано',
                                'email': email,
                                'phone': phone or 'Не указан'
                            }
                            contact_found = True
                            logger.info(f"✅ Извлечены контакты: {name}, {email}, {phone}")
                            break
                if contact_found:
                    break
        
        # Если контакты не найдены по паттернам, пробуем альтернативный метод
        if not contact_found:
            logger.info("⚠️ Основные паттерны не сработали, пробуем альтернативный поиск...")
            
            # Ищем имя
            name_match = re.search(r'Контактное лицо[:\s]*([А-ЯЁ][А-ЯЁа-яё\s\-]+?)(?:\s*<|</|Эл\.|Email|$)', contact_section, re.IGNORECASE)
            if not name_match:
                # Ищем капитализированное имя из 2-3 слов
                name_match = re.search(r'([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?)', contact_section)
            
            contact_name = name_match.group(1).strip() if name_match else 'Не указано'
            contact_name = re.sub(r'<[^>]+>', '', contact_name)
            contact_name = re.sub(r'\s+', ' ', contact_name).strip()
            
            # Ищем email
            email_match = re.search(r'[\w\.\-]+@[\w\.\-]+\.\w+', contact_section)
            email = email_match.group(0) if email_match else 'Не указан'
            
            # Ищем телефон
            phone_match = re.search(r'(?:Телефон|Тел)[:\s]*([+\d\s\(\)\-]{8,})', contact_section, re.IGNORECASE)
            if not phone_match:
                phone_match = re.search(r'(\+?7[\d\s\(\)\-]{9,}|8[\d\s\(\)\-]{9,})', contact_section)
            
            phone = 'Не указан'
            if phone_match:
                raw_phone = phone_match.group(1).strip() if len(phone_match.groups()) > 0 else phone_match.group(0).strip()
                raw_phone = re.sub(r'[^\d\+]', '', raw_phone)
                
                # Нормализация
                if raw_phone.startswith('8') and len(raw_phone) == 11:
                    raw_phone = '+7' + raw_phone[1:]
                elif raw_phone.startswith('7') and len(raw_phone) == 11:
                    raw_phone = '+7' + raw_phone[1:]
                elif not raw_phone.startswith('+7') and len(raw_phone) == 10:
                    raw_phone = '+7' + raw_phone
                
                # Форматирование
                if raw_phone.startswith('+7') and len(raw_phone) == 12:
                    phone = f"+7 ({raw_phone[2:5]}) {raw_phone[5:8]}-{raw_phone[8:10]}-{raw_phone[10:12]}"
                else:
                    phone = raw_phone
            
            contacts = {'name': contact_name, 'email': email, 'phone': phone}
            logger.info(f"✅ Контакты (альтернативный поиск): {contact_name}, {email}, {phone}")
        
        details['contacts'] = contacts

        # 8) Дополнительная информация
        additional_info = ''
        info_keywords = ['Дополнительная информация', 'Дополнительно', 'Примечание', 'Описание', 'Комментарий']
        for keyword in info_keywords:
            for tag in soup.find_all(['h3', 'h4', 'h5', 'h6', 'strong', 'b']):
                if keyword.lower() in tag.get_text(strip=True).lower():
                    next_elem = tag.find_next(['p', 'div', 'td', 'span'])
                    if next_elem:
                        additional_info = next_elem.get_text(strip=True, separator=' ')
                        break
            if additional_info:
                break
        if not additional_info:
            for text in soup.stripped_strings:
                if keyword.lower() in text.lower() and len(text) > len(keyword) + 10:
                    additional_info = text
                    break
        if additional_info:
            details['additional_info'] = additional_info
            logger.info(f"✅ Найдена дополнительная информация: {additional_info[:100]}...")

        # 9) Ссылки
        links_info = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            text_val = a.get_text(strip=True)
            if 'support' in href or 'support' in text_val.lower():
                links_info.append(f"Поддержка: {href}")
            elif any(word in text_val.lower() for word in ['приглашен', 'заявк', 'заявлен', 'реестр']):
                links_info.append(f"{text_val}: {href}")
        text_link_patterns = [
            r'Мои приглашения:\s*(/\S+)',
            r'Мои заявки:\s*(/\S+)',
            r'Мои заявления ПКО:\s*(/\S+)',
            r'Вернуться в Реестр объявлений:\s*(/\S+)'
        ]
        for pattern in text_link_patterns:
            matches = re.findall(pattern, all_text)
            for match in matches:
                links_info.append(f"Ссылка: {match}")
        if links_info:
            details['related_links'] = '\n'.join(links_info[:10])

        for key in ['start_date', 'end_date', 'additional_info', 'related_links']:
            if details.get(key) is None:
                details[key] = ''

        logger.info(f"✅ Детали {trade_id}: group={details.get('group')}, category={details.get('category')}, контакты={contacts}")
        return details

    except Exception as e:
        logger.error(f"❌ Ошибка при получении деталей закупки {trade_id}: {e}", exc_info=True)
        return {}

def fetch_documents_from_public_page(trade_id):
    """Парсим публичную HTML-страницу закупки и ищем прямые ссылки на файлы"""
    documents = []
    try:
        page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
        logger.info(f"🌐 Парсим публичную страницу: {page_url}")
        response = session.get(page_url, timeout=15)

        if response.status_code != 200:
            logger.info(f"Публичная страница {trade_id} вернула статус {response.status_code}")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')

        # 1) Ссылки <a href>
        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            if not href:
                continue

            # Ищем расширения файлов или пути к файлам
            if re.search(r'\.(pdf|docx?|xlsx?|xls|zip|rar|jpg|jpeg|png)(?:\?|$)', href, flags=re.I) or '/files/' in href or '/uploads/' in href:
                full_url = href if href.startswith('http') else urljoin(BASE_URL, href)
                name = a.get_text(strip=True) or os.path.basename(unquote(full_url.split('?')[0]))
                document = {
                    'id': f"public_{hash(full_url) & 0xFFFFFFFF}",
                    'name': name,
                    'url': full_url,
                    'download_url': full_url,
                    'type': get_file_type(name),
                    'icon': get_file_icon(name),
                    'size': '',
                    'source': 'public_page',
                    'real_document': True
                }
                documents.append(document)

        # 2) Теги <img src> — могут быть полезны для изображений
        for img in soup.find_all('img', src=True):
            src = img['src'].strip()
            if not src:
                continue
            if re.search(r'\.(jpg|jpeg|png)(?:\?|$)', src, flags=re.I):
                full_url = src if src.startswith('http') else urljoin(BASE_URL, src)
                name = img.get('alt', '') or os.path.basename(unquote(full_url.split('?')[0]))
                document = {
                    'id': f"public_{hash(full_url) & 0xFFFFFFFF}",
                    'name': name or full_url.split('/')[-1],
                    'url': full_url,
                    'download_url': full_url,
                    'type': get_file_type(name),
                    'icon': get_file_icon(name),
                    'size': '',
                    'source': 'public_page',
                    'real_document': True
                }
                documents.append(document)

        # 3) Атрибуты data-* и скрипты — искать простые ключи с URL
        for tag in soup.find_all(attrs=True):
            for attr in ('data-file', 'data-href', 'data-url', 'data-src'):
                if attr in tag.attrs:
                    val = tag.attrs.get(attr)
                    if not val:
                        continue
                    if isinstance(val, (list, tuple)):
                        val = val[0]
                    if re.search(r'\.(pdf|docx?|xlsx?|xls|zip|rar|jpg|jpeg|png)(?:\?|$)', str(val), flags=re.I) or '/files/' in str(val):
                        full_url = val if str(val).startswith('http') else urljoin(BASE_URL, str(val))
                        name = os.path.basename(unquote(full_url.split('?')[0]))
                        document = {
                            'id': f"public_{hash(full_url) & 0xFFFFFFFF}",
                            'name': name,
                            'url': full_url,
                            'download_url': full_url,
                            'type': get_file_type(name),
                            'icon': get_file_icon(name),
                            'size': '',
                            'source': 'public_page',
                            'real_document': True
                        }
                        documents.append(document)

        # Убираем дубли по download_url
        unique = {}
        for d in documents:
            key = d.get('download_url')
            if key and key not in unique:
                unique[key] = d

        result = list(unique.values())
        logger.info(f"🔎 Публичная страница {trade_id}: найдено уникальных файлов {len(result)}")
        return result

    except Exception as e:
        logger.info(f"Ошибка при парсинге публичной страницы {trade_id}: {e}")
        return []


def download_document_content(download_url, doc_name):
    """Скачиваем содержимое документа с авторизацией"""
    try:
        logger.info(f"📥 Скачиваем: {doc_name}")
        
        response = session.get(download_url, timeout=30, stream=True)
        
        if response.status_code == 200:
            content = response.content
            logger.info(f"✅ Успешно скачан: {doc_name} ({len(content)} bytes)")
            return content
        else:
            logger.error(f"❌ Ошибка скачивания {doc_name}: {response.status_code}")
            return None
            
    except Exception as e:
        logger.error(f"❌ Ошибка при скачивании {doc_name}: {e}")
        return None

def get_file_type(filename):
    """Определяем тип файла"""
    if not filename:
        return 'file'
    
    ext = filename.split('.')[-1].lower() if '.' in filename else ''
    type_map = {
        'pdf': 'PDF', 'doc': 'Word', 'docx': 'Word',
        'xls': 'Excel', 'xlsx': 'Excel', 'zip': 'Archive',
        'rar': 'Archive', 'jpg': 'Image', 'jpeg': 'Image',
        'png': 'Image'
    }
    return type_map.get(ext, 'File')

def get_file_icon(filename):
    """Определяем иконку файла"""
    if not filename:
        return 'file'
    
    ext = filename.split('.')[-1].lower() if '.' in filename else ''
    icon_map = {
        'pdf': 'file-pdf', 'doc': 'file-word', 'docx': 'file-word',
        'xls': 'file-excel', 'xlsx': 'file-excel', 'zip': 'file-archive',
        'rar': 'file-archive', 'jpg': 'file-image', 'jpeg': 'file-image',
        'png': 'file-image'
    }
    return icon_map.get(ext, 'file')

def parse_date(date_string):
    if not date_string:
        return ""
    try:
        if 'T' in date_string:
            return date_string.split('T')[0]
        elif ' ' in date_string:
            return date_string.split(' ')[0]
        else:
            return date_string
    except:
        return date_string

def extract_numeric_amount(amount_str):
    if not amount_str:
        return 0.0
    try:
        clean_str = re.sub(r'[^\d,.]', '', str(amount_str))
        if not clean_str:
            return 0.0
        if ',' in clean_str and '.' in clean_str:
            if clean_str.rfind(',') > clean_str.rfind('.'):
                clean_str = clean_str.replace('.', '').replace(',', '.')
            else:
                clean_str = clean_str.replace(',', '')
        elif ',' in clean_str:
            clean_str = clean_str.replace(',', '.')
        return float(clean_str)
    except:
        return 0.0

def safe_filename(filename):
    if not filename:
        return "document"
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    if len(filename) > 150:
        name, ext = os.path.splitext(filename)
        filename = name[:150-len(ext)] + ext
    return filename


# ===== ЛОТЫ =====
def fetch_procurement_lots(trade_id):
    """Получаем таблицу лотов для закупки: сначала API (/lots), затем HTML-фолбэк."""
    try:
        setup_authentication()
    except Exception:
        logger.info('setup_authentication skipped for lots')
    lots = []

    # 1) Пробуем прямой эндпоинт лотов: /api/public/trade/buys/{id}/lots
    try:
        api_url = f"{API_BASE_URL}/api/public/trade/buys/{trade_id}/lots"
        resp = session.get(api_url, timeout=15)
        if resp.status_code == 200:
            data = resp.json() if resp.text else {}
            raw_lots = []
            if isinstance(data, dict):
                raw_lots = data.get('data') or data.get('lots') or []
            for lot in raw_lots:
                quantity = extract_numeric_amount(lot.get('count'))
                price = extract_numeric_amount(lot.get('price'))
                amount = extract_numeric_amount(lot.get('amount'))
                if amount == 0 and quantity and price:
                    amount = round(quantity * price, 2)

                unit_info = lot.get('unit') or {}
                item_info = lot.get('item') or {}

                # Попытаемся извлечь ссылки на файл ТЗ из возможных полей API
                lot_files = []
                
                # 1) Сначала ищем в массиве files (основной источник)
                api_files = lot.get('files') or []
                if isinstance(api_files, list):
                    for file_obj in api_files:
                        if isinstance(file_obj, dict):
                            file_url = file_obj.get('url')
                            if file_url:
                                lot_files.append({
                                    'id': f"lotfile_{lot.get('id')}_{file_obj.get('id', '')}",
                                    'name': file_obj.get('name', f"Техническое задание (лот {lot.get('name') or item_info.get('name') or lot.get('id')})"),
                                    'url': file_url,
                                    'download_url': file_url,
                                    'type': get_file_type(file_obj.get('name', '')),
                                    'icon': get_file_icon(file_obj.get('name', '')),
                                    'size': file_obj.get('size', ''),
                                    'mime': file_obj.get('mime', ''),
                                    'source': 'lot',
                                    'real_document': True
                                })
                
                # 2) Потом ищем в отдельных полях API (резерв)
                possible_file_keys = [
                    'file', 'file_url', 'url', 'specification', 'specification_url',
                    'tech_file', 'technical_file', 'task_url', 'attachment', 'attachment_url'
                ]
                for key in possible_file_keys:
                    val = lot.get(key)
                    if isinstance(val, str) and len(val.strip()) > 3:
                        href = val.strip()
                        if not href.startswith('http'):
                            href = urljoin(BASE_URL, href)
                        # Проверяем, не добавили ли мы уже этот файл
                        if not any(f.get('download_url') == href for f in lot_files):
                            lot_files.append({
                                'id': f"lotfile_{lot.get('id') or lot.get('number') or ''}_{key}",
                                'name': f"Техническое задание (лот {lot.get('name') or item_info.get('name') or lot.get('number') or lot.get('id')})",
                                'url': href,
                                'download_url': href,
                                'type': get_file_type(href),
                                'icon': get_file_icon(href),
                                'size': '',
                                'mime': '',
                                'source': 'lot',
                                'real_document': True
                            })

                lots.append({
                    'id': str(lot.get('id') or lot.get('number') or ''),
                    'ozu_code': item_info.get('code') or lot.get('code') or '',
                    'tnved_code': lot.get('tnved_code') or '',
                    'name': lot.get('name') or item_info.get('name') or '',
                    'characteristic': lot.get('description') or '',
                    'unit': unit_info.get('name') or unit_info.get('code') or '',
                    'quantity': quantity,
                    'price': price,
                    'amount': amount,
                    'files': lot_files,
                })
            # Не возвращаем сразу — ниже попробуем обогатить лоты ссылками на ТЗ (HTML/Selenium)
            # if lots:
            #     return lots
    except Exception as e:
        logger.info(f"Ошибка при получении лотов через API /lots: {e}")

    # 2) Пробуем общий объект закупки (иногда там вложены лоты)
    try:
        api_url = f"{API_BASE_URL}/api/public/trade/buys/{trade_id}"
        resp = session.get(api_url, timeout=15)
        if resp.status_code == 200:
            data = resp.json() if resp.text else {}
            raw_lots = data.get('lots') or data.get('tradeLots') or data.get('trade_lots') or data.get('items') or []
            for lot in raw_lots:
                quantity = extract_numeric_amount(lot.get('quantity') or lot.get('qty') or lot.get('count'))
                price = extract_numeric_amount(lot.get('price') or lot.get('unit_price') or lot.get('unitPrice'))
                amount = extract_numeric_amount(lot.get('amount') or lot.get('sum') or lot.get('total'))
                if amount == 0 and quantity and price:
                    amount = round(quantity * price, 2)

                # Ссылки на файлы в другом варианте API
                lot_files = []
                
                # 1) Сначала ищем в массиве files
                api_files = lot.get('files') or []
                if isinstance(api_files, list):
                    for file_obj in api_files:
                        if isinstance(file_obj, dict):
                            file_url = file_obj.get('url')
                            if file_url:
                                lot_files.append({
                                    'id': f"lotfile_{lot.get('id')}_{file_obj.get('id', '')}",
                                    'name': file_obj.get('name', f"Техническое задание (лот {lot.get('name') or lot.get('title') or lot.get('id')})"),
                                    'url': file_url,
                                    'download_url': file_url,
                                    'type': get_file_type(file_obj.get('name', '')),
                                    'icon': get_file_icon(file_obj.get('name', '')),
                                    'size': file_obj.get('size', ''),
                                    'mime': file_obj.get('mime', ''),
                                    'source': 'lot',
                                    'real_document': True
                                })
                
                # 2) Потом ищем в отдельных полях API (резерв)
                possible_file_keys = [
                    'file', 'file_url', 'url', 'specification', 'specification_url',
                    'tech_file', 'technical_file', 'task_url', 'attachment', 'attachment_url'
                ]
                for key in possible_file_keys:
                    val = lot.get(key)
                    if isinstance(val, str) and len(val.strip()) > 3:
                        href = val.strip()
                        if not href.startswith('http'):
                            href = urljoin(BASE_URL, href)
                        # Проверяем, не добавили ли мы уже этот файл
                        if not any(f.get('download_url') == href for f in lot_files):
                            lot_files.append({
                                'id': f"lotfile_{lot.get('id') or lot.get('lot_id') or lot.get('lotId') or ''}_{key}",
                                'name': f"Техническое задание (лот {lot.get('name') or lot.get('title') or lot.get('id')})",
                                'url': href,
                                'download_url': href,
                                'type': get_file_type(href),
                                'icon': get_file_icon(href),
                                'size': '',
                                'mime': '',
                                'source': 'lot',
                                'real_document': True
                            })

                lots.append({
                    'id': str(lot.get('id') or lot.get('lot_id') or lot.get('lotId') or ''),
                    'ozu_code': lot.get('ozu_code') or lot.get('ozm_code') or '',
                    'tnved_code': lot.get('tnved_code') or lot.get('tn_ved_code') or '',
                    'name': lot.get('name') or lot.get('title') or '',
                    'characteristic': lot.get('characteristic') or lot.get('description') or '',
                    'unit': lot.get('unit') or lot.get('unit_name') or lot.get('measure') or '',
                    'quantity': quantity,
                    'price': price,
                    'amount': amount,
                    'files': lot_files,
                })
            # Не возвращаем сразу — ниже попробуем обогатить лоты ссылками на ТЗ (HTML/Selenium)
            # if lots:
            #     return lots
    except Exception as e:
        logger.info(f"Ошибка при получении лотов через API: {e}")

    # 3) Фолбэк: парсим HTML таблицу лотов
    try:
        page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
        response = session.get(page_url, timeout=15)
        if response.status_code != 200:
            return lots
        soup = BeautifulSoup(response.text, 'html.parser')

        table = None
        for t in soup.find_all('table'):
            headers = [th.get_text(strip=True).lower() for th in t.find_all('th')]
            if headers and any('лот' in h for h in headers):
                table = t
                break
            if headers and any('код' in h and 'оз' in h for h in headers):
                table = t
                break
        if not table:
            return lots

        for row in table.find_all('tr')[1:]:
            tds = row.find_all('td')
            cells = [td.get_text(strip=True) for td in tds]
            if len(cells) < 6:
                continue
            # Ищем ссылку "Скачать файл" в последней ячейке
            lot_files = []
            if tds:
                last_td = tds[-1]
                a = last_td.find('a', href=True)
                if a and a['href']:
                    href = a['href'].strip()
                    if not href.startswith('http'):
                        href = urljoin(BASE_URL, href)
                    # Формируем понятное имя файла
                    lot_name = cells[3] if len(cells) > 3 else cells[0]
                    display_name = a.get_text(strip=True) or f"Техническое задание (лот {lot_name})"
                    lot_files.append({
                        'id': f"lotfile_html_{cells[0] if cells else ''}",
                        'name': display_name,
                        'url': href,
                        'download_url': href,
                        'type': get_file_type(display_name),
                        'icon': get_file_icon(display_name),
                        'size': '',
                        'mime': '',
                        'source': 'lot',
                        'real_document': True
                    })

            # Формируем/сливаем лот
            html_lot = {
                'id': cells[0] if len(cells) > 0 else '',
                'ozu_code': cells[1] if len(cells) > 1 else '',
                'tnved_code': cells[2] if len(cells) > 2 else '',
                'name': cells[3] if len(cells) > 3 else '',
                'characteristic': cells[4] if len(cells) > 4 else '',
                'unit': cells[5] if len(cells) > 5 else '',
                'quantity': extract_numeric_amount(cells[6]) if len(cells) > 6 else 0.0,
                'price': extract_numeric_amount(cells[7]) if len(cells) > 7 else 0.0,
                'amount': extract_numeric_amount(cells[8]) if len(cells) > 8 else 0.0,
                'files': lot_files,
            }
            merged = False
            for ex in lots:
                if (ex.get('id') and ex.get('id') == html_lot['id']) or (
                    ex.get('name') and ex.get('name') == html_lot['name']
                ):
                    ex.setdefault('files', [])
                    # добавляем новые ссылки, избегая дублей по download_url
                    existing = {f.get('download_url') for f in ex['files'] if f.get('download_url')}
                    for f in lot_files:
                        if f.get('download_url') not in existing:
                            ex['files'].append(f)
                    merged = True
                    break
            if not merged:
                lots.append(html_lot)
    except Exception as e:
        logger.info(f"Ошибка парсинга лотов из HTML {trade_id}: {e}")

    # 4) Фолбэк: рендерим страницу через Selenium для SPA и извлекаем ссылку "Скачать файл"
    try:
        # Если файлов у лотов нет, пытаемся обогатить данные через браузерный рендер
        if not lots or all(len(l.get('files', []) or []) == 0 for l in lots):
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            import time as sleep_time

            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36")

            try:
                driver = webdriver.Chrome(options=chrome_options)
            except Exception:
                try:
                    from webdriver_manager.chrome import ChromeDriverManager
                    driver = webdriver.Chrome(ChromeDriverManager().install(), options=chrome_options)
                except Exception as _:
                    raise
            driver.set_page_load_timeout(30)
            driver.set_script_timeout(30)

            # Прогреваем домен, добавляем localStorage/cookies (если есть)
            driver.get("https://qpartners.kz/")
            auth_cookie = os.getenv('AUTH_COOKIE', '')
            token_cookie = os.getenv('TOKEN_COOKIE', '')
            try:
                if auth_cookie:
                    driver.execute_script("window.localStorage.setItem('auth', arguments[0]);", auth_cookie)
                if token_cookie:
                    driver.execute_script("window.localStorage.setItem('token', arguments[0]);", token_cookie)
            except Exception:
                pass
            try:
                if auth_cookie:
                    driver.add_cookie({"name": "auth", "value": auth_cookie, "domain": "qpartners.kz"})
                if token_cookie:
                    driver.add_cookie({"name": "token", "value": token_cookie, "domain": "qpartners.kz"})
            except Exception:
                pass

            driver.get(f"https://qpartners.kz/public/buys/show/{trade_id}")
            sleep_time.sleep(8)
            html = driver.page_source
            driver.quit()

            soup_r = BeautifulSoup(html, 'html.parser')
            table = None
            for t in soup_r.find_all('table'):
                headers = [th.get_text(strip=True).lower() for th in t.find_all('th')]
                if headers and any('лот' in h for h in headers):
                    table = t; break
                if headers and any('техническое задание' in h for h in headers):
                    table = t; break
            if table:
                parsed_rows = []
                for row in table.find_all('tr')[1:]:
                    tds = row.find_all('td')
                    cells = [td.get_text(strip=True) for td in tds]
                    if len(cells) < 4:
                        continue
                    a = (tds[-1].find('a', href=True) if tds else None)
                    href = ''
                    if a and a['href']:
                        href = a['href'].strip()
                        if not href.startswith('http'):
                            href = urljoin(BASE_URL, href)
                    parsed_rows.append({
                        'id': cells[0] if len(cells) > 0 else '',
                        'ozu_code': cells[1] if len(cells) > 1 else '',
                        'tnved_code': cells[2] if len(cells) > 2 else '',
                        'name': cells[3] if len(cells) > 3 else '',
                        'href': href,
                    })

                # Сопоставляем по имени лота или добавляем новый с файлом
                for pr in parsed_rows:
                    if not pr['href']:
                        continue
                    matched = False
                    for l in lots:
                        nm1 = (l.get('name') or '').strip()
                        nm2 = (pr.get('name') or '').strip()
                        if nm1 and nm2 and nm1 == nm2:
                            l.setdefault('files', [])
                            l['files'].append({
                                'id': f"lotfile_render_{l.get('id') or pr['id']}",
                                'name': f"Техническое задание (лот {nm1})",
                                'url': pr['href'],
                                'download_url': pr['href'],
                                'type': get_file_type(pr['href']),
                                'icon': get_file_icon(pr['href']),
                                'size': '',
                                'mime': '',
                                'source': 'lot',
                                'real_document': True
                            })
                            matched = True
                            break
                    if not matched:
                        lots.append({
                            'id': pr['id'],
                            'ozu_code': pr['ozu_code'],
                            'tnved_code': pr['tnved_code'],
                            'name': pr['name'],
                            'characteristic': '',
                            'unit': '',
                            'quantity': 0.0,
                            'price': 0.0,
                            'amount': 0.0,
                            'files': [{
                                'id': f"lotfile_render_{pr['id']}",
                                'name': f"Техническое задание (лот {pr['name']})",
                                'url': pr['href'],
                                'download_url': pr['href'],
                                'type': get_file_type(pr['href']),
                                'icon': get_file_icon(pr['href']),
                                'size': '',
                                'mime': '',
                                'source': 'lot',
                                'real_document': True
                            }]
                        })
    except Exception as e:
        logger.info(f"Ошибка Selenium-обогащения лотов {trade_id}: {e}")

    return lots

# ========== РОУТЫ ==========
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/debug/refresh')
def debug_refresh():
    """Страница диагностики обновления данных."""
    with open('debug_refresh.html', 'r', encoding='utf-8') as f:
        return f.read()

@app.route('/api/procurements')
def get_procurements():
    data = load_cache()
    return jsonify({
        "success": True,
        "count": len(data),
        "procurements": data
    })

@app.route('/api/categories')
def get_categories():
    """Возвращает список всех категорий из кэша закупок"""
    # Получаем уникальные категории из закупок в кэше
    all_procurements = load_cache()
    categories_set = set()
    category_counts = {}
    
    for proc in all_procurements:
        cat = proc.get('category', 'Прочее')
        categories_set.add(cat)
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    # Формируем список с иконками
    category_icons = {
        'Ремонт и обслуживание': '🔧',
        'Сварочные материалы': '⚡',
        'Запчасти и расходные материалы': '⚙️',
        'Видеонаблюдение': '📹',
        'Видеонаблюдение': '📹',
        'Монтаж и пусконаладка': '🔨',
        'Оборудование': '🏭',
        'Услуги персонала': '👥',
        'Транспортные услуги': '🚚',
        'Аренда оборудования': '🏗️',
        'Электрооборудование': '⚡',
        'Проектные работы': '📐',
        'Трубопроводы и фитинги': '🔩',
        'Техническое обслуживание': '🛠️',
        'Технический аудит': '📋',
        'Строительные материалы': '🧱',
        'Прочее': '📦',
    }
    
    categories = []
    for cat in sorted(categories_set):
        categories.append({
            'id': len(categories) + 1,
            'name': cat,
            'count': category_counts.get(cat, 0),
            'icon': category_icons.get(cat, '📦')
        })
    
    return jsonify({
        "success": True,
        "count": len(categories),
        "categories": categories
    })

@app.route('/api/groups')
def get_groups():
    """Возвращает список всех групп товаров"""
    groups = fetch_groups_from_api()
    return jsonify({
        "success": True,
        "count": len(groups),
        "groups": groups
    })


@app.route('/admin/categories')
def admin_categories_page():
    """Admin page to view/edit inferred_category_map.json"""
    try:
        with open('inferred_category_map.json', 'r', encoding='utf-8') as f:
            data = f.read()
    except Exception:
        data = '{}'
    return render_template('admin_categories.html', json_data=data)


@app.route('/api/admin/categories', methods=['POST'])
def save_admin_categories():
    """Save edited category map (expects JSON in request body as 'map')"""
    try:
        new_map = request.form.get('map') or request.get_data(as_text=True)
        if not new_map:
            return jsonify({'success': False, 'error': 'Empty payload'}), 400

        # parse JSON
        parsed = json.loads(new_map)

        # Validation: top-level must be an object/dict
        if not isinstance(parsed, dict):
            return jsonify({'success': False, 'error': 'Top-level JSON must be an object/dict'}), 400

        # Validate values: allow either string or object containing a name
        for k, v in parsed.items():
            if not isinstance(k, str):
                return jsonify({'success': False, 'error': f'Invalid key type: {k}. Keys must be strings.'}), 400
            if not (isinstance(v, str) or isinstance(v, dict)):
                return jsonify({'success': False, 'error': f'Invalid value for key {k}. Must be string or object.'}), 400

        # Create backups directory
        backups_dir = 'backups'
        os.makedirs(backups_dir, exist_ok=True)

        # Backup existing inferred map if present
        try:
            if os.path.exists('inferred_category_map.json'):
                ts = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
                bak_name = os.path.join(backups_dir, f'inferred_category_map.json.{ts}.bak')
                shutil.copyfile('inferred_category_map.json', bak_name)
        except Exception as e:
            logger.warning(f"Не удалось создать бэкап мапы: {e}")

        # Persist new map
        with open('inferred_category_map.json', 'w', encoding='utf-8') as f:
            json.dump(parsed, f, ensure_ascii=False, indent=2)

        # Apply map to cache (normalize and update categories where possible)
        changed = 0
        try:
            if os.path.exists(DATA_FILE):
                # backup cache first
                ts2 = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
                cache_bak = os.path.join(backups_dir, f"{DATA_FILE}.{ts2}.bak")
                shutil.copyfile(DATA_FILE, cache_bak)

                cache = load_cache()
                for item in cache:
                    orig = item.get('category') or ''
                    new_cat = orig or 'Прочее'

                    # attempt to find category id hints in the item
                    cat_id = None
                    fd = item.get('full_details') if isinstance(item.get('full_details'), dict) else {}
                    if isinstance(fd, dict):
                        if 'ref_submissions_categories_id' in fd:
                            cat_id = fd.get('ref_submissions_categories_id')
                        elif 'category_id' in fd:
                            cat_id = fd.get('category_id')
                    # top-level keys
                    if cat_id is None:
                        cat_id = item.get('ref_submissions_categories_id') or item.get('category_id') or item.get('categoryId')

                    # if we have an id and it's in parsed map, use it
                    if cat_id is not None:
                        key = str(cat_id)
                        if key in parsed:
                            val = parsed[key]
                            if isinstance(val, dict):
                                nm = val.get('final_name') or val.get('suggested_name') or next(iter(val.values()), None)
                            else:
                                nm = val
                            if nm:
                                new_cat = normalize_category(nm)
                    else:
                        # normalize whatever category string exists
                        new_cat = normalize_category(new_cat)

                    if new_cat != orig:
                        item['category'] = new_cat
                        changed += 1

                if changed > 0:
                    save_cache(cache)
        except Exception as e:
            logger.error(f"Ошибка применения мапы к кэшу: {e}")

        return jsonify({'success': True, 'message': 'Map saved', 'count': len(parsed), 'changed_in_cache': changed})
    except json.JSONDecodeError as e:
        return jsonify({'success': False, 'error': f'JSON parse error: {e.msg}'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/parsing-status')
def get_parsing_status():
    """Возвращает статус текущего парсинга"""
    return jsonify({
        "success": True,
        "is_parsing": parsing_status['is_parsing'],
        "progress": parsing_status['progress'],
        "total": parsing_status['total'],
        "current": parsing_status['current'],
        "message": parsing_status['message'],
        "estimated_time": parsing_status['estimated_time']
    })

@app.route('/cache/meta')
def cache_meta():
    """Возвращает информацию о состоянии кэша."""
    import os
    cache_file = 'procurements_cache.json'
    
    if os.path.exists(cache_file):
        stat = os.stat(cache_file)
        cached_data = load_cache()
        return jsonify({
            "success": True,
            "cache_exists": True,
            "file_size": stat.st_size,
            "modified": stat.st_mtime,
            "record_count": len(cached_data),
            "last_modified_human": str(stat.st_mtime)
        })
    else:
        return jsonify({
            "success": True,
            "cache_exists": False,
            "record_count": 0
        })

@app.route('/refresh')
def refresh():
    try:
        # Получаем параметры из запроса
        fast_mode = request.args.get('fast', 'false').lower() == 'true'
        max_pages = request.args.get('pages', None)
        if max_pages:
            try:
                max_pages = int(max_pages)
            except:
                max_pages = None
        
        logger.info("🟢 >>> REFRESH ЗАПРОС ПОЛУЧЕН <<<")
        logger.info(f"🔄 Запрос на обновление данных (fast_mode={fast_mode}, max_pages={max_pages})")

        # Если уже идёт парсинг — сообщаем клиенту
        if parsing_status.get('is_parsing'):
            logger.info("ℹ️ Парсинг уже выполняется, верну статус")
            return jsonify({"success": True, "message": "Парсинг уже запущен", "is_parsing": True})

        # Запускаем парсинг в фоне
        def _background_refresh(fast, pages):
            global parsing_status
            cache_file = 'procurements_cache.json'
            try:
                logger.info("🔷 Фоновый парсинг: старт")
                parsing_status['is_parsing'] = True
                parsing_status['progress'] = 0
                try:
                    data = fetch_procurements_from_api(fast_mode=fast, max_pages=pages)
                    if data and len(data) > 0:
                        logger.info(f"💾 Фон: сохраняю кэш ({len(data)} записей)")
                        try:
                            # Атомарная запись: используем временный файл
                            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, dir=os.path.dirname(cache_file) or '.') as tmp:
                                json.dump({"data": data}, tmp, ensure_ascii=False, indent=2)
                                tmp_path = tmp.name
                            shutil.move(tmp_path, cache_file)
                            logger.info(f"✅ Кэш успешно сохранён: {len(data)} записей")
                        except Exception as e:
                            logger.error(f"❌ КРИТИЧЕСКАЯ ОШИБКА при сохранении кэша: {e}", exc_info=True)
                            raise
                    else:
                        logger.warning("⚠️ Фон: парсинг вернул пустой результат, не сохраняю")
                except Exception as e:
                    logger.error(f"❌ Ошибка во время парсинга или сохранения: {e}", exc_info=True)
                    raise
            except Exception as e:
                logger.error(f"❌ КРИТИЧЕСКАЯ ОШИБКА в фоновом парсинге: {e}", exc_info=True)
                parsing_status['message'] = f'❌ Ошибка парсинга: {str(e)[:100]}'
            finally:
                parsing_status['is_parsing'] = False
                parsing_status['progress'] = 100
                if 'message' not in parsing_status or not parsing_status['message'].startswith('❌'):
                    parsing_status['message'] = '✅ Парсинг завершён'
                logger.info("🟢 ПАРСИНГ ЗАВЕРШЕН, СТАТУС УСТАНОВЛЕН FALSE")

        import threading
        t = threading.Thread(target=_background_refresh, args=(fast_mode, max_pages), daemon=True)
        t.start()

        return jsonify({"success": True, "message": "Парсинг запущен в фоне", "is_parsing": True})
            
    except Exception as e:
        logger.error(f"❌ ОШИБКА в refresh(): {type(e).__name__}: {e}", exc_info=True)
        cached_data = load_cache()
        return jsonify({
            "success": False,
            "error": str(e),
            "count": len(cached_data),
            "procurements": cached_data
        })

@app.route('/sync')
def sync():
    """Быстрая дельта-синхронизация: удаляет исчезнувшие закупки, добавляет новые."""
    try:
        if parsing_status.get('is_parsing'):
            return jsonify({"success": True, "message": "Синхронизация уже запущена", "is_parsing": True})
        
        def _background_sync():
            global parsing_status
            try:
                logger.info("⚡ >>> ДЕЛЬТА-СИНХРОНИЗАЦИЯ СТАРТОВАНА <<<")
                result = delta_sync_procurements()
                logger.info(f"✅ РЕЗУЛЬТАТ СИНХРОНИЗАЦИИ: {result}")
            except Exception as e:
                logger.error(f"❌ ОШИБКА при синхронизации: {e}", exc_info=True)
                parsing_status['message'] = f'❌ Ошибка синхронизации: {str(e)[:100]}'
            finally:
                parsing_status['is_parsing'] = False
                logger.info("✅ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА")
        
        import threading
        t = threading.Thread(target=_background_sync, daemon=True)
        t.start()
        
        return jsonify({"success": True, "message": "Синхронизация запущена в фоне", "is_parsing": True})
    
    except Exception as e:
        logger.error(f"❌ ОШИБКА в sync(): {type(e).__name__}: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)})

@app.route('/debug/count-mismatch')
def debug_count_mismatch():
    """Отладка: показывает расхождение между кэшем и API"""
    try:
        # Кэш
        cached = load_cache()
        cached_ids = {str(p.get('id')) for p in cached if p.get('id')}
        
        # Найти дубликаты
        id_counts = {}
        duplicates = []
        for p in cached:
            pid = str(p.get('id'))
            if pid:
                id_counts[pid] = id_counts.get(pid, 0) + 1
                if id_counts[pid] > 1:
                    duplicates.append(pid)
        
        # API
        api_ids, api_total = fetch_procurement_ids_from_api()
        
        # Разница
        only_in_cache = cached_ids - api_ids  # Нужно удалить
        only_on_api = api_ids - cached_ids    # Нужно добавить
        
        return jsonify({
            "success": True,
            "cache_count": len(cached),
            "cache_ids_count": len(cached_ids),
            "duplicates_count": len(set(duplicates)),
            "duplicates": sorted(list(set(duplicates))),
            "api_count": api_total,
            "api_ids_count": len(api_ids),
            "only_in_cache": sorted(list(only_in_cache)),
            "only_in_cache_count": len(only_in_cache),
            "only_on_api": sorted(list(only_on_api)),
            "only_on_api_count": len(only_on_api),
            "recommendation": "Запусти /cleanup-duplicates чтобы удалить дубликаты" if len(set(duplicates)) > 0 else ("Запусти /sync" if len(only_in_cache) > 0 or len(only_on_api) > 0 else "✅ Все хорошо")
        })
    except Exception as e:
        logger.error(f"❌ Ошибка в debug_count_mismatch: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)})

@app.route('/cleanup-duplicates')
def cleanup_duplicates():
    """Удаляет дубликаты из кэша, оставляя первое вхождение каждого ID"""
    try:
        cached = load_cache()
        seen_ids = set()
        cleaned = []
        duplicates_removed = 0
        
        for p in cached:
            pid = str(p.get('id'))
            if pid and pid not in seen_ids:
                cleaned.append(p)
                seen_ids.add(pid)
            elif pid:
                duplicates_removed += 1
                logger.info(f"🗑️  Удален дубликат ID {pid}")
        
        save_cache(cleaned)
        
        return jsonify({
            "success": True,
            "before": len(cached),
            "after": len(cleaned),
            "duplicates_removed": duplicates_removed,
            "message": f"✅ Удалено {duplicates_removed} дубликатов"
        })
    except Exception as e:
        logger.error(f"❌ Ошибка в cleanup_duplicates: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)})

@app.route('/health')
def health_check():
    """Health check endpoint для мониторинга"""
    try:
        # Проверяем доступ к кешу
        cache_exists = os.path.exists(DATA_FILE)
        cache_size_mb = os.path.getsize(DATA_FILE) / (1024 * 1024) if cache_exists else 0
        
        # Считаем uptime
        uptime_seconds = (datetime.now() - APP_START_TIME).total_seconds()
        uptime_hours = uptime_seconds / 3600
        
        # Системные ресурсы
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        
        # Статус парсинга
        is_parsing = parsing_status.get('is_parsing', False)
        
        cached = load_cache() if cache_exists else []
        
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "uptime_hours": round(uptime_hours, 2),
            "uptime_seconds": int(uptime_seconds),
            "cache": {
                "exists": cache_exists,
                "size_mb": round(cache_size_mb, 2),
                "records_count": len(cached),
                "path": DATA_FILE
            },
            "parsing": {
                "is_active": is_parsing,
                "progress": parsing_status.get('progress', 0),
                "message": parsing_status.get('message', '')
            },
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_mb": round(memory.available / (1024 * 1024), 2)
            },
            "authentication": {
                "cookies_count": len(COOKIES)
            }
        })
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/api/procurement/<trade_id>/documents')
def get_procurement_documents(trade_id):
    """Получаем документы для конкретной закупки"""
    try:
        documents = fetch_documents_for_procurement_authenticated(trade_id)
        
        return jsonify({
            "success": True,
            "documents": documents,
            "count": len(documents),
            "trade_id": trade_id
        })
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/debug/procurement_html/<trade_id>')
def debug_procurement_html(trade_id):
    """Возвращает сырую HTML-страницу закупки (для отладки)"""
    try:
        setup_authentication()
    except Exception:
        pass
    page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
    resp = session.get(page_url, timeout=15)
    return resp.text, 200, {'Content-Type': 'text/html; charset=utf-8'}


@app.route('/admin/update-contacts')
def admin_update_contacts():
    """Фоновое обновление contacts в кэше батчами.
    Параметры: limit (по умолчанию 20), offset (по умолчанию 0), save_every (по умолчанию 5)
    Обновляет только те закупки, где phone отсутствует или равен "Не указан".
    """
    try:
        limit = int(request.args.get('limit', 20))
        offset = int(request.args.get('offset', 0))
        save_every = int(request.args.get('save_every', 5))

        data = load_cache()
        total = len(data)
        if total == 0:
            return jsonify({"success": False, "message": "Кэш пуст"}), 400

        start = max(0, offset)
        end = min(total, start + max(1, limit))
        if start >= total:
            return jsonify({"success": False, "message": "offset вне диапазона"}), 400

        logger.info(f"🧩 Обновление контактов: диапазон {start}:{end} из {total}")

        def _worker(range_start, range_end, save_step):
            updated = 0
            checked = 0
            for idx in range(range_start, range_end):
                try:
                    item = data[idx]
                    pid = item.get('id')
                    # пропускаем если уже есть телефон и он не 'Не указан'
                    existing = item.get('contacts') if isinstance(item.get('contacts'), dict) else {}
                    phone_val = (existing.get('phone') or '').strip() if isinstance(existing, dict) else ''
                    if phone_val and phone_val.lower() != 'не указан':
                        checked += 1
                        continue

                    logger.info(f"📞 Обновляю контакты для {pid} (#{idx})")
                    live = fetch_procurement_full_details(pid)
                    contacts = live.get('contacts') or {}
                    # Подставляем только если что-то нашли
                    if isinstance(contacts, dict):
                        item['contacts'] = {
                            'name': contacts.get('name') or existing.get('name') or 'Не указано',
                            'email': contacts.get('email') or existing.get('email') or 'Не указан',
                            'phone': contacts.get('phone') or existing.get('phone') or 'Не указан',
                        }
                        # считаем обновление успешным, если телефон теперь не "Не указан"
                        if (item['contacts'].get('phone') or '').strip().lower() != 'не указан':
                            updated += 1
                    checked += 1

                    # Периодически сохраняем, чтобы не потерять прогресс
                    if updated > 0 and (updated % save_step == 0):
                        try:
                            save_cache(data)
                        except Exception as e:
                            logger.warning(f"Не удалось промежуточно сохранить кэш: {e}")

                    # Защита от 429: небольшая задержка между итерациями
                    time.sleep(0.5)
                except Exception as e:
                    logger.warning(f"Ошибка при обновлении контактов индекса {idx}: {e}")
                    continue

            # финальное сохранение
            try:
                save_cache(data)
            except Exception as e:
                logger.error(f"Ошибка финального сохранения кэша: {e}")

            parsing_status['message'] = f"Контакты обновлены: {updated}/{range_end - range_start} (учтено уже имеющихся: {checked})"
            logger.info(f"✅ Завершено обновление контактов: {updated} из {range_end - range_start}")

        import threading
        t = threading.Thread(target=_worker, args=(start, end, save_every), daemon=True)
        t.start()

        return jsonify({
            "success": True,
            "message": "Фоновое обновление контактов запущено",
            "range": [start, end],
            "estimated": (end - start) * 10  # очень грубая оценка, сек.
        })
    except Exception as e:
        logger.error(f"Ошибка запуска admin_update_contacts: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500



@app.route('/api/procurement/<trade_id>/lots')
def get_procurement_lots(trade_id):
    """Возвращает лоты для закупки."""
    try:
        lots = fetch_procurement_lots(trade_id)
        return jsonify({"success": True, "count": len(lots), "lots": lots})
    except Exception as e:
        logger.error(f"❌ Ошибка при получении лотов {trade_id}: {e}", exc_info=True)
        return jsonify({"success": False, "message": "Не удалось получить лоты"}), 500

@app.route('/api/procurement/<trade_id>/info')
def get_procurement_info(trade_id):
    """Получаем полную информацию о закупке - всегда обновляем live-данными, если доступны."""
    try:
        data = load_cache()
        procurement = None
        for p in data:
            if str(p.get('id')) == str(trade_id) or p.get('id') == trade_id:
                procurement = p
                break

        if not procurement:
            return jsonify({"success": False, "error": "Закупка не найдена"})

        logger.info(f"⚡ Получаем свежие данные для закупки {trade_id}...")
        live = fetch_procurement_full_details(trade_id)

        if live and isinstance(live, dict):
            # Обновляем ключи, но не перезаписываем валидными пустыми значениями
            for key in ['title', 'number', 'organizer', 'amount', 'method', 'status',
                        'start_date', 'end_date', 'description', 'additional_info',
                        'tables_info', 'related_links']:
                val = live.get(key)
                if val and str(val).strip() not in ['', 'None', 'null']:
                    procurement[key] = val

            if live.get('contacts') and isinstance(live.get('contacts'), dict):
                procurement['contacts'] = live.get('contacts')

            # Структурированные поля (для фронтенда)
            procurement['structured_details'] = {
                'basic_info': {
                    'title': procurement.get('title'),
                    'number': procurement.get('number'),
                    'organizer': procurement.get('organizer'),
                    'amount': procurement.get('amount'),
                    'method': procurement.get('method'),
                    'status': procurement.get('status'),
                    'start_date': procurement.get('start_date'),
                    'end_date': procurement.get('end_date')
                },
                'description': procurement.get('description'),
                'additional_info': procurement.get('additional_info', live.get('additional_info')),
                'contacts': procurement.get('contacts', live.get('contacts', {})),
                'tables_info': procurement.get('tables_info', live.get('tables_info')),
                'related_links': procurement.get('related_links', live.get('related_links')),
                'raw_data': live
            }
            
            # Сохраняем обновленные данные в кэш (только если даты обновились)
            if live.get('start_date') or live.get('end_date'):
                save_cache(data)
                logger.info(f"💾 Кэш обновлен для закупки {trade_id}")

        try:
            procurement['lots'] = fetch_procurement_lots(trade_id)
        except Exception as e:
            logger.info(f"Ошибка получения лотов для {trade_id}: {e}")
            procurement['lots'] = []
        return jsonify({"success": True, "procurement": procurement})
    except Exception as e:
        logger.error(f"Ошибка в get_procurement_info: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)})


@app.route('/download-procurement-documents/<trade_id>')
def download_procurement_documents(trade_id):
    """Скачиваем документы закупки - ТОЛЬКО РЕАЛЬНЫЕ ФАЙЛЫ"""
    try:
        documents = fetch_documents_for_procurement_authenticated(trade_id)
        
        # Фильтруем ТОЛЬКО реальные документы (не информационные)
        real_documents = [doc for doc in documents if doc.get('real_document', False)]
        
        if not real_documents:
            return jsonify({"success": False, "error": "Реальные документы для скачивания не найдены"})
        
        zip_buffer = BytesIO()
        successful_downloads = 0
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for doc in real_documents:
                try:
                    doc_name = doc.get('name', 'document')
                    download_url = doc.get('download_url')
                    
                    if download_url:
                        content = download_document_content(download_url, doc_name)
                        if content:
                            safe_name = safe_filename(doc_name)
                            zip_file.writestr(safe_name, content)
                            successful_downloads += 1
                            logger.info(f"✅ Добавлен в архив: {doc_name}")
                        else:
                            # Если не удалось скачать, создаем файл с информацией
                            info_content = f"Не удалось скачать: {doc_name}\nURL: {download_url}".encode('utf-8')
                            zip_file.writestr(f"ОШИБКА_{safe_filename(doc_name)}.txt", info_content)
                except Exception as e:
                    logger.error(f"❌ Ошибка обработки документа: {e}")
                    error_content = f"Ошибка: {str(e)}".encode('utf-8')
                    zip_file.writestr(f"ОШИБКА_{safe_filename(doc_name)}.txt", error_content)
        
        if successful_downloads == 0:
            return jsonify({"success": False, "error": "Не удалось скачать ни одного документа"})
        
        zip_buffer.seek(0)
        filename = f"документы_закупки_{trade_id}.zip"
        
        return send_file(
            zip_buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/zip'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/download-all')
def download_all_data():
    """Скачать все данные в CSV"""
    try:
        data = load_cache()
        
        if not data:
            return jsonify({"success": False, "error": "Нет данных для скачивания"})
        
        # Создаем CSV
        import csv
        import io
        csv_text = io.StringIO()
        csv_writer = csv.writer(csv_text, delimiter=',', quotechar='"', quoting=csv.QUOTE_MINIMAL)
        # Заголовки
        headers = ['ID', 'Номер', 'Наименование', 'Сумма', 'Метод', 'Дата начала', 
                  'Дата окончания', 'Статус', 'Ссылка', 'Документов']
        csv_writer.writerow(headers)
        # Данные
        for item in data:
            csv_writer.writerow([
                item.get('id', ''),
                item.get('number', ''),
                item.get('title', '')[:100],
                item.get('amount', ''),
                item.get('method', ''),
                item.get('start_date', ''),
                item.get('end_date', ''),
                item.get('status', ''),
                item.get('link', ''),
                len(item.get('documents', []))
            ])
        # Переводим текстовый CSV в байты
        csv_bytes = io.BytesIO(csv_text.getvalue().encode('utf-8'))
        csv_bytes.seek(0)
        return send_file(
            csv_bytes,
            as_attachment=True,
            download_name='закупки_qpartners.csv',
            mimetype='text/csv'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/stats')
def get_stats():
    """Статистика"""
    data = load_cache()
    
    stats = {
        "total": len(data),
        "with_documents": len([p for p in data if p.get('documents')]),
        "total_documents": sum(len(p.get('documents', [])) for p in data)
    }
    
    return jsonify({"success": True, "stats": stats})

@app.route('/debug-auth')
def debug_auth():
    """Отладка авторизации"""
    try:
        is_authenticated = setup_authentication()
        
        # Проверяем доступ к API
        test_url = f"{API_BASE_URL}/api/public/trade/buys"
        response = session.get(test_url, params={"page": 1, "per_page": 1}, timeout=10)
        
        return jsonify({
            "authenticated": is_authenticated,
            "test_api_status": response.status_code,
            "cookies_count": len(session.cookies)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/debug/dates/<trade_id>')
def debug_dates(trade_id):
    """Отладочная страница: показывает все варианты найденных дат и контекст вокруг них."""
    try:
        try:
            setup_authentication()
        except Exception:
            pass

        page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
        response = session.get(page_url, timeout=15)

        result = {
            "trade_id": trade_id,
            "status_code": response.status_code,
            "html_length": len(response.text) if response.status_code == 200 else 0,
            "found_dates": [],
            "raw_text_samples": []
        }

        all_text = response.text if response.status_code == 200 else ""
        date_patterns = [
            r'\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{4}',
            r'\d{4}[\.\-/]\d{1,2}[\.\-/]\d{1,2}',
            r'\d{1,2}\s+[а-яА-ЯёЁ]+\s+\d{4}',
            r'Дата начала[^<>\n]*?(\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{4})',
            r'Дата окончания[^<>\n]*?(\d{1,2}[\.\-/]\d{1,2}[\.\-/]\d{4})',
        ]

        for pat in date_patterns:
            for m in re.findall(pat, all_text, re.IGNORECASE):
                if isinstance(m, tuple):
                    raw = m[0]
                else:
                    raw = m
                raw = str(raw).strip()
                if raw and len(raw) > 3:
                    parsed = parse_and_format_date(raw)
                    if parsed:
                        result["found_dates"].append({"raw": raw, "parsed": parsed, "pattern": pat})

        # Сэмплы текста вокруг первых найденных raw вхождений
        for i in range(min(5, len(result["found_dates"]))):
            raw = result["found_dates"][i]["raw"]
            idx = all_text.find(raw)
            if idx != -1:
                start = max(0, idx - 120)
                end = min(len(all_text), idx + len(raw) + 120)
                sample = all_text[start:end].replace('\n', ' ').replace('\r', ' ')
                result["raw_text_samples"].append(sample)

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)})


@app.route('/test-real-documents/<trade_id>')
def test_real_documents(trade_id):
    """Тестируем поиск РЕАЛЬНЫХ документов"""
    try:
        documents = fetch_documents_for_procurement_authenticated(trade_id)
        real_documents = [doc for doc in documents if doc.get('real_document', False)]
        
        return jsonify({
            "trade_id": trade_id,
            "all_documents_count": len(documents),
            "real_documents_count": len(real_documents),
            "real_documents": real_documents,
            "all_documents": documents
        })
    except Exception as e:
        return jsonify({"error": str(e)})

if __name__ == '__main__':
    if not os.path.exists('templates'):
        os.makedirs('templates')
        print("📁 Создана папка templates")

    # Создаем НОРМАЛЬНЫЙ HTML шаблон
    template_path = os.path.join('templates', 'index.html')
    if not os.path.exists(template_path):
        with open(template_path, 'w', encoding='utf-8') as f:
            f.write('''<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Парсер закупок QPartners</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        :root {
            --primary: #2c3e50;
            --secondary: #3498db;
            --success: #27ae60;
            --warning: #f39c12;
            --danger: #e74c3c;
        }
        
        body {
            background: #f8f9fa;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            min-height: 100vh;
        }
        
        .navbar {
            background: linear-gradient(135deg, var(--primary), #34495e);
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .stats-card {
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 3px 10px rgba(0,0,0,0.08);
            transition: transform 0.3s;
            border-top: 4px solid var(--secondary);
        }
        
        .stats-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.12);
        }
        
        .stats-icon {
            font-size: 2.5rem;
            margin-bottom: 15px;
            opacity: 0.9;
        }
        
        .procurement-item {
            background: white;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
            border-left: 4px solid var(--secondary);
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
            transition: all 0.3s;
        }
        
        .procurement-item:hover {
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            transform: translateY(-2px);
            border-left-color: var(--success);
        }
        
        .procurement-number {
            font-weight: 700;
            color: var(--primary);
            font-size: 1.1rem;
        }
        
        .document-badge {
            font-size: 0.8rem;
            padding: 4px 8px;
            border-radius: 20px;
        }
        
        .btn-action {
            border-radius: 20px;
            padding: 8px 20px;
            font-weight: 500;
            transition: all 0.3s;
            margin-right: 8px;
            margin-bottom: 8px;
        }
        
        .btn-action:hover {
            transform: scale(1.05);
        }
        
        .btn-primary {
            background: linear-gradient(135deg, var(--secondary), #2980b9);
            border: none;
        }
        
        .btn-success {
            background: linear-gradient(135deg, var(--success), #229954);
            border: none;
        }
        
        .btn-warning {
            background: linear-gradient(135deg, var(--warning), #e67e22);
            border: none;
        }
        
        .search-box {
            position: relative;
        }
        
        .search-box i {
            position: absolute;
            left: 15px;
            top: 50%;
            transform: translateY(-50%);
            color: #6c757d;
        }
        
        .search-box input {
            padding-left: 40px;
            border-radius: 20px;
        }
        
        .filter-btn {
            background: white;
            border: 2px solid #e9ecef;
            border-radius: 20px;
            padding: 6px 15px;
            margin-right: 10px;
            margin-bottom: 10px;
            transition: all 0.3s;
            font-size: 0.9rem;
        }
        
        .filter-btn:hover, .filter-btn.active {
            background: var(--secondary);
            color: white;
            border-color: var(--secondary);
        }
        
        .loading-overlay {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.7);
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 9999;
            flex-direction: column;
            color: white;
        }
        
        .spinner-border {
            width: 3rem;
            height: 3rem;
        }
        
        .document-item {
            padding: 12px 15px;
            background: #f8f9fa;
            border-radius: 8px;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            border: 1px solid #e9ecef;
        }
        
        .file-icon {
            width: 40px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 8px;
            margin-right: 15px;
        }
        
        .pdf-icon {
            background: #ffebee;
            color: #f44336;
        }
        
        .word-icon {
            background: #e8f0fe;
            color: #4285f4;
        }
        
        .excel-icon {
            background: #e8f5e9;
            color: #0f9d58;
        }
        
        .archive-icon {
            background: #fff3e0;
            color: #ff9800;
        }
        
        .status-badge {
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 500;
        }
        
        .status-active {
            background: #d4edda;
            color: #155724;
        }
        
        .status-completed {
            background: #e2e3e5;
            color: #383d41;
        }
        
        .status-draft {
            background: #fff3cd;
            color: #856404;
        }
        
        .status-cancelled {
            background: #f8d7da;
            color: #721c24;
        }
        
        .table th {
            font-weight: 600;
            background: #f8f9fa;
            border-bottom: 2px solid #dee2e6;
        }
        
        .table-hover tbody tr:hover {
            background-color: rgba(52, 152, 219, 0.05);
        }
        
        .progress {
            height: 8px;
            border-radius: 4px;
            margin-top: 10px;
        }
        
        .toast {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 9999;
            min-width: 300px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        
        .modal-header {
            background: linear-gradient(135deg, var(--primary), #34495e);
            color: white;
        }
        
        .last-update {
            font-size: 0.9rem;
            color: #6c757d;
        }
    </style>
</head>
<body>
    <!-- Навигация -->
    <nav class="navbar navbar-expand-lg navbar-dark">
        <div class="container">
            <a class="navbar-brand" href="#">
                <i class="fas fa-file-contract me-2"></i>Парсер закупок QPartners
            </a>
            <div class="d-flex align-items-center">
                <span class="text-light me-3 d-none d-md-block last-update">
                    <i class="fas fa-clock me-1"></i>Обновлено: <span id="last-update">-</span>
                </span>
                <button class="btn btn-outline-light btn-sm" onclick="testAuth()">
                    <i class="fas fa-wifi me-1"></i>Проверить
                </button>
            </div>
        </div>
    </nav>

    <!-- Основной контент -->
    <div class="container py-4">
        <!-- Статистика -->
        <div class="row mb-4">
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <div class="stats-icon text-primary">
                        <i class="fas fa-list-alt"></i>
                    </div>
                    <h3 id="total-count">0</h3>
                    <p class="text-muted mb-0">Всего закупок</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <div class="stats-icon text-success">
                        <i class="fas fa-file-pdf"></i>
                    </div>
                    <h3 id="documents-count">0</h3>
                    <p class="text-muted mb-0">Документов</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <div class="stats-icon text-warning">
                        <i class="fas fa-filter"></i>
                    </div>
                    <h3 id="filtered-count">0</h3>
                    <p class="text-muted mb-0">Отфильтровано</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card text-center">
                    <div class="stats-icon text-info">
                        <i class="fas fa-database"></i>
                    </div>
                    <h3 id="cache-size">-</h3>
                    <p class="text-muted mb-0">Размер кэша</p>
                </div>
            </div>
        </div>

        <!-- Панель управления -->
        <div class="card mb-4">
            <div class="card-header" style="background: linear-gradient(135deg, var(--primary), #34495e); color: white;">
                <i class="fas fa-cogs me-2"></i>Управление парсингом
            </div>
            <div class="card-body">
                <div class="d-flex flex-wrap gap-2 mb-3">
                    <button class="btn btn-primary btn-action" onclick="refreshData()">
                        <i class="fas fa-sync-alt me-2"></i>Обновить данные
                    </button>
                    <button class="btn btn-primary btn-action" style="background: #ff9800;" onclick="refreshDataFast()" title="Быстрый парсинг без документов">
                        <i class="fas fa-bolt me-2"></i>Быстрое обновление
                    </button>
                    <button class="btn btn-success btn-action" onclick="loadData()">
                        <i class="fas fa-download me-2"></i>Загрузить из кэша
                    </button>
                    <button class="btn btn-warning btn-action" onclick="downloadAll()">
                        <i class="fas fa-file-excel me-2"></i>Экспорт в CSV
                    </button>
                    <button class="btn btn-info btn-action" onclick="window.location.href='/stats'">
                        <i class="fas fa-chart-bar me-2"></i>Статистика
                    </button>
                    <button class="btn btn-secondary btn-action" onclick="clearFilters()">
                        <i class="fas fa-times me-2"></i>Сбросить фильтры
                    </button>
                </div>
                
                <!-- Прогресс бар -->
                <div id="progress-container" class="mt-3" style="display: none;">
                    <div class="d-flex justify-content-between mb-2">
                        <span id="progress-text">Парсинг данных...</span>
                        <span id="progress-percent">0%</span>
                    </div>
                    <div class="progress">
                        <div id="progress-bar" class="progress-bar progress-bar-striped progress-bar-animated" 
                             role="progressbar" style="width: 0%"></div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Фильтры -->
        <div class="card mb-4">
            <div class="card-header" style="background: linear-gradient(135deg, #f8f9fa, #e9ecef);">
                <i class="fas fa-filter me-2 text-primary"></i>Фильтры и поиск
            </div>
            <div class="card-body">
                <div class="row mb-3">
                    <div class="col-md-8">
                        <div class="search-box">
                            <i class="fas fa-search"></i>
                            <input type="text" class="form-control" id="search-input" placeholder="Поиск по номеру или названию...">
                        </div>
                    </div>
                    <div class="col-md-4">
                        <select class="form-control" id="status-filter" style="border-radius: 20px;">
                            <option value="">Все статусы</option>
                            <option value="Активна">Активные</option>
                            <option value="Завершена">Завершенные</option>
                            <option value="Отменена">Отмененные</option>
                            <option value="Черновик">Черновики</option>
                        </select>
                    </div>
                </div>
                
                <div class="mb-3">
                    <label class="form-label fw-bold">Категории:</label>
                    <div id="categories-container" class="d-flex flex-wrap">
                        <button class="filter-btn active" data-category="">Все</button>
                        <!-- Категории будут загружены динамически -->
                    </div>
                </div>
            </div>
        </div>

        <!-- Загрузка -->
        <div id="loading" class="text-center py-5" style="display: none;">
            <div class="spinner-border text-primary"></div>
            <p class="mt-3 fs-5">Загрузка данных...</p>
        </div>

        <!-- Таблица закупок -->
        <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center" 
                 style="background: linear-gradient(135deg, #f8f9fa, #e9ecef);">
                <div>
                    <i class="fas fa-list me-2 text-primary"></i>Список закупок
                    <span class="badge bg-primary ms-2" id="table-count">0</span>
                </div>
                <div class="btn-group">
                    <button class="btn btn-sm btn-outline-primary" onclick="showAll()">Все</button>
                    <button class="btn btn-sm btn-outline-success" onclick="showWithDocs()">С документами</button>
                </div>
            </div>
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover mb-0">
                        <thead class="table-light">
                            <tr>
                                <th width="12%">Номер</th>
                                <th width="35%">Наименование</th>
                                <th width="12%">Сумма</th>
                                <th width="10%">Метод</th>
                                <th width="10%">Статус</th>
                                <th width="10%">Дата</th>
                                <th width="11%">Действия</th>
                            </tr>
                        </thead>
                        <tbody id="procurements-table">
                            <tr>
                                <td colspan="7" class="text-center py-5">
                                    <div class="spinner-border text-primary"></div>
                                    <p class="mt-3">Загрузка данных...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
            <div class="card-footer">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        Показано <span id="showing-count">0</span> из <span id="total-showing">0</span> закупок
                    </div>
                    <nav>
                        <ul class="pagination pagination-sm mb-0" id="pagination">
                            <!-- Пагинация будет здесь -->
                        </ul>
                    </nav>
                </div>
            </div>
        </div>
    </div>

    <!-- Модальное окно документов -->
    <div class="modal fade" id="documentsModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">
                        <i class="fas fa-folder-open me-2"></i>Документы закупки
                    </h5>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body" id="documentsContent">
                    <div class="text-center py-4">
                        <div class="spinner-border text-primary"></div>
                        <p class="mt-3">Загрузка документов...</p>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
                    <button type="button" class="btn btn-primary" id="downloadAllBtn">
                        <i class="fas fa-download me-1"></i>Скачать все
                    </button>
                </div>
            </div>
        </div>
    </div>

    <!-- Загрузка -->
    <div id="loadingOverlay" class="loading-overlay" style="display: none;">
        <div class="spinner-border"></div>
        <h4 class="mt-3" id="loadingText">Загрузка...</h4>
        <div class="progress mt-3" style="width: 300px;">
            <div class="progress-bar progress-bar-striped progress-bar-animated" style="width: 100%"></div>
        </div>
    </div>

    <!-- Toasts -->
    <div id="toastContainer" class="toast-container position-fixed top-0 end-0 p-3"></div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // Глобальные переменные
        let allProcurements = [];
        let filteredProcurements = [];
        let currentProcurementId = null;
        let currentPage = 1;
        let itemsPerPage = 20;

        // Инициализация
        document.addEventListener('DOMContentLoaded', function() {
            loadCategories();
            loadData();
            setupEventListeners();
        });

        // Загрузка категорий с сервера
        function loadCategories() {
            fetch('/api/categories')
                .then(response => response.json())
                .then(data => {
                    if (data.success && data.categories) {
                        const container = document.getElementById('categories-container');
                        // Очищаем, оставляя кнопку "Все"
                        container.innerHTML = '<button class="filter-btn active" data-category="">Все</button>';
                        
                        // Добавляем категории
                        data.categories.forEach(category => {
                            const btn = document.createElement('button');
                            btn.className = 'filter-btn';
                            btn.dataset.category = category.name;
                            btn.textContent = category.name;
                            btn.title = `ID: ${category.id}`;
                            btn.addEventListener('click', function() {
                                document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
                                this.classList.add('active');
                                filterProcurements();
                            });
                            container.appendChild(btn);
                        });
                        
                        console.log(`✅ Загружено ${data.categories.length} категорий`);
                    }
                })
                .catch(error => {
                    console.warn('⚠️ Не удалось загрузить категории:', error);
                    // Категории по умолчанию остаются
                });
        }

        // Настройка обработчиков
        function setupEventListeners() {
            // Поиск
            document.getElementById('search-input').addEventListener('input', function() {
                filterProcurements();
            });

            // Фильтр статуса
            document.getElementById('status-filter').addEventListener('change', function() {
                filterProcurements();
            });

            // Делегирование событий для категорий (они загружаются динамически)
            document.addEventListener('click', function(e) {
                if (e.target.classList.contains('filter-btn')) {
                    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
                    e.target.classList.add('active');
                    filterProcurements();
                }
            });
        }

        // Загрузка данных
        function loadData() {
            showLoading('Загрузка данных...');
            
            fetch('/api/procurements')
                .then(response => {
                    if (!response.ok) {
                        throw new Error('Ошибка сети: ' + response.status);
                    }
                    return response.json();
                })
                .then(data => {
                    hideLoading();
                    
                    if (data.success) {
                        allProcurements = data.procurements;
                        filteredProcurements = [...allProcurements];
                        
                        updateStats();
                        displayProcurementsTable();
                        updateLastUpdate();
                        showToast('✅ Данные успешно загружены', 'success');
                    } else {
                        showToast('❌ Ошибка: ' + data.error, 'danger');
                    }
                })
                .catch(error => {
                    hideLoading();
                    showToast('❌ Ошибка сети: ' + error.message, 'danger');
                    console.error('Ошибка:', error);
                });
        }

        // Обновление данных
        function refreshData() {
            showLoading('Парсинг данных с сайта...');
            document.getElementById('progress-container').style.display = 'block';
            
            let statusCheckInterval;
            
            // Функция для проверки статуса парсинга
            let consecutiveErrors = 0;
            const MAX_ERRORS = 120; // Позволяем до 120 ошибок подряд (2 минуты сетевых проблем)
            const POLLING_INTERVAL = 1000; // Проверка каждую секунду
            const REQUEST_TIMEOUT = 60000; // 60 сек таймаут на запрос (для долгих операций)
            
            function checkParsingStatus() {
                // Увеличенный таймаут для долгих запросов
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT);
                
                fetch('/api/parsing-status', { signal: controller.signal })
                    .then(response => {
                        clearTimeout(timeoutId);
                        return response.json();
                    })
                    .then(data => {
                        consecutiveErrors = 0; // Сбрасываем счётчик ошибок при успехе
                        
                        if (data.is_parsing) {
                            // Парсинг еще в процессе
                            const progress = data.progress || 0;
                            const text = data.message || `Парсинг: ${progress}%`;
                            // Гарантируем что progress-container всегда видим
                            document.getElementById('progress-container').style.display = 'block';
                            updateProgress(progress, text);
                            
                            // Показываем сообщение в консоли
                            console.log(`📊 Парсинг: ${data.current}/${data.total}, ${progress}%`);
                        } else {
                            // Парсинг завершен, прекращаем проверку
                            clearInterval(statusCheckInterval);
                            
                            // Загружаем обновленные данные
                            console.log('✅ Парсинг завершен, загружаю данные...');
                            loadData();
                            
                            setTimeout(() => {
                                hideLoading();
                                // Показываем финальный статус немного дольше
                                setTimeout(() => {
                                    document.getElementById('progress-container').style.display = 'none';
                                }, 2000);
                                showToast('✅ Парсинг завершен! Данные обновлены.', 'success');
                            }, 500);
                        }
                    })
                    .catch(error => {
                        clearTimeout(timeoutId);
                        consecutiveErrors++;
                        const errorMsg = error.name === 'AbortError' ? 'timeout' : error.message;
                        console.warn(`⚠️ Ошибка при проверке статуса (${consecutiveErrors}/${MAX_ERRORS}): ${errorMsg}`);
                        
                        // Только останавливаем после многих попыток
                        if (consecutiveErrors >= MAX_ERRORS) {
                            clearInterval(statusCheckInterval);
                            hideLoading();
                            document.getElementById('progress-container').style.display = 'none';
                            showToast('❌ Потеряна связь с сервером. Попробуйте обновить страницу.', 'danger');
                        } else {
                            // Продолжаем ждать - парсинг идёт
                            // Гарантируем что progress-container остаётся видим
                            document.getElementById('progress-container').style.display = 'block';
                            updateProgress(0, `⏳ Ожидание ответа сервера... (${consecutiveErrors}/${MAX_ERRORS})`);
                        }
                    });
            }
            
            // Запускаем парсинг
            fetch('/refresh', { method: 'GET' })
                .then(response => response.json())
                .then(data => {
                    console.log('📡 Ответ от сервера:', data);
                    
                    
                    // Первая проверка сразу
                    checkParsingStatus();
                                    // Начинаем проверку статуса с регулярным интервалом
                                    statusCheckInterval = setInterval(checkParsingStatus, POLLING_INTERVAL);
                })
                .catch(error => {
                    hideLoading();
                    document.getElementById('progress-container').style.display = 'none';
                    showToast('❌ Ошибка при запуске парсинга: ' + error.message, 'danger');
                    console.error('Ошибка:', error);
                });
        }

        // Быстрое обновление данных (без документов)
        function refreshDataFast() {
            showLoading('⚡ Быстрый парсинг (без документов)...');
            document.getElementById('progress-container').style.display = 'block';
            
            let statusCheckInterval;
            
            // Функция для проверки статуса парсинга
            let consecutiveErrors = 0;
            const MAX_ERRORS = 120; // Позволяем до 120 ошибок подряд (2 минуты сетевых проблем)
            const POLLING_INTERVAL = 1000; // Проверка каждую секунду
            const REQUEST_TIMEOUT = 60000; // 60 сек таймаут на запрос
            
            function checkParsingStatus() {
                // Увеличенный таймаут для долгих запросов
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT);
                
                fetch('/api/parsing-status', { signal: controller.signal })
                    .then(response => {
                        clearTimeout(timeoutId);
                        return response.json();
                    })
                    .then(data => {
                        consecutiveErrors = 0; // Сбрасываем счётчик ошибок при успехе
                        
                        if (data.is_parsing) {
                            // Парсинг еще в процессе
                            const progress = data.progress || 0;
                            const text = `⚡ ${data.message || `Быстрый парсинг: ${progress}%`}`;
                                                        // Гарантируем что progress-container всегда видим
                                                        document.getElementById('progress-container').style.display = 'block';
                            updateProgress(progress, text);
                            
                            // Показываем сообщение в консоли
                            console.log(`⚡ Быстрый парсинг: ${data.current}/${data.total}, ${progress}%`);
                        } else {
                            // Парсинг завершен, прекращаем проверку
                            clearInterval(statusCheckInterval);
                            
                            // Загружаем обновленные данные
                            console.log('✅ Быстрый парсинг завершен, загружаю данные...');
                            loadData();
                            
                            setTimeout(() => {
                                hideLoading();
                                // Показываем финальный статус немного дольше
                                setTimeout(() => {
                                    document.getElementById('progress-container').style.display = 'none';
                                }, 2000);
                                showToast('⚡ Быстрый парсинг завершен! Данные обновлены.', 'success');
                            }, 500);
                        }
                    })
                    .catch(error => {
                        clearTimeout(timeoutId);
                        consecutiveErrors++;
                        const errorMsg = error.name === 'AbortError' ? 'timeout' : error.message;
                        console.warn(`⚠️ Ошибка при проверке статуса (${consecutiveErrors}/${MAX_ERRORS}): ${errorMsg}`);
                        
                        // Только останавливаем после многих попыток
                        if (consecutiveErrors >= MAX_ERRORS) {
                            clearInterval(statusCheckInterval);
                            hideLoading();
                            document.getElementById('progress-container').style.display = 'none';
                            showToast('❌ Потеряна связь с сервером. Попробуйте обновить страницу.', 'danger');
                        } else {
                            // Продолжаем ждать - парсинг идёт
                            // Гарантируем что progress-container остаётся видим
                            document.getElementById('progress-container').style.display = 'block';
                            updateProgress(0, `⏳ Ожидание ответа сервера... (${consecutiveErrors}/${MAX_ERRORS})`);
                        }
                    });
            }
            
            // Запускаем БЫСТРЫЙ парсинг
            fetch('/refresh?fast=true', { method: 'GET' })
                .then(response => response.json())
                .then(data => {
                    console.log('📡 Ответ от сервера (быстрый режим):', data);
                    
                                        // Начинаем проверку статуса с регулярным интервалом
                                        statusCheckInterval = setInterval(checkParsingStatus, POLLING_INTERVAL);
                    
                    // Первая проверка сразу
                    checkParsingStatus();
                })
                .catch(error => {
                    hideLoading();
                    document.getElementById('progress-container').style.display = 'none';
                    showToast('❌ Ошибка при запуске быстрого парсинга: ' + error.message, 'danger');
                    console.error('Ошибка:', error);
                });
        }

        // Фильтрация
        function filterProcurements() {
            const searchTerm = document.getElementById('search-input').value.toLowerCase();
            const statusFilter = document.getElementById('status-filter').value;
            const activeCategoryBtn = document.querySelector('.filter-btn.active');
            const category = activeCategoryBtn ? activeCategoryBtn.dataset.category : '';

            filteredProcurements = allProcurements.filter(procurement => {
                // Поиск по тексту
                if (searchTerm) {
                    const searchInNumber = (procurement.number || '').toLowerCase().includes(searchTerm);
                    const searchInTitle = (procurement.title || '').toLowerCase().includes(searchTerm);
                    if (!searchInNumber && !searchInTitle) return false;
                }

                // Фильтр по статусу
                if (statusFilter && procurement.status !== statusFilter) return false;

                // Фильтр по категории
                if (category && procurement.category !== category) return false;

                return true;
            });

            currentPage = 1;
            displayProcurementsTable();
            updateStats();
        }

        // Показать все
        function showAll() {
            filteredProcurements = [...allProcurements];
            document.getElementById('search-input').value = '';
            document.getElementById('status-filter').value = '';
            document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelector('.filter-btn[data-category=""]').classList.add('active');
            
            currentPage = 1;
            displayProcurementsTable();
            updateStats();
        }

        // Показать с документами
        function showWithDocs() {
            filteredProcurements = allProcurements.filter(p => 
                p.documents && p.documents.length > 0
            );
            currentPage = 1;
            displayProcurementsTable();
            updateStats();
            showToast(`Показаны закупки с документами: ${filteredProcurements.length} шт.`, 'info');
        }

        // Очистить фильтры
        function clearFilters() {
            showAll();
            showToast('✅ Фильтры очищены', 'success');
        }

        // Отображение таблицы
        function displayProcurementsTable() {
            const tbody = document.getElementById('procurements-table');
            
            if (filteredProcurements.length === 0) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="7" class="text-center py-5">
                            <i class="fas fa-inbox fa-3x text-muted mb-3"></i>
                            <h5>Закупки не найдены</h5>
                            <p class="text-muted">Попробуйте изменить параметры поиска</p>
                            <button class="btn btn-primary" onclick="showAll()">
                                <i class="fas fa-times me-1"></i>Сбросить фильтры
                            </button>
                        </td>
                    </tr>
                `;
                updatePagination();
                return;
            }

            // Пагинация
            const startIndex = (currentPage - 1) * itemsPerPage;
            const endIndex = startIndex + itemsPerPage;
            const currentItems = filteredProcurements.slice(startIndex, endIndex);

            tbody.innerHTML = currentItems.map(procurement => {
                const docCount = procurement.documents ? procurement.documents.length : 0;
                const docBadge = docCount > 0 ? 
                    `<span class="badge bg-success document-badge">${docCount}</span>` : 
                    `<span class="badge bg-secondary document-badge">0</span>`;

                const statusClass = getStatusClass(procurement.status);
                const statusText = procurement.status || 'Неизвестно';

                return `
                    <tr>
                        <td class="procurement-number">${procurement.number || 'Без номера'}</td>
                        <td>
                            <div class="d-flex align-items-start">
                                <div class="flex-grow-1">
                                    <div class="fw-semibold">${procurement.title || 'Без названия'}</div>
                                    <small class="text-muted">${procurement.organizer || ''}</small>
                                </div>
                                <a href="${procurement.link}" target="_blank" class="ms-2" title="Открыть на сайте">
                                    <i class="fas fa-external-link-alt text-primary"></i>
                                </a>
                            </div>
                        </td>
                        <td>${procurement.amount || 'Не указана'}</td>
                        <td>${procurement.method || 'Не указан'}</td>
                        <td>
                            <span class="status-badge ${statusClass}">${statusText}</span>
                        </td>
                        <td>${procurement.start_date || ''}</td>
                        <td>
                            <div class="btn-group btn-group-sm">
                                <button class="btn btn-outline-info" onclick="showDocuments('${procurement.id}')" 
                                        title="Документы">
                                    <i class="fas fa-folder-open"></i> ${docBadge}
                                </button>
                                ${docCount > 0 ? `
                                    <button class="btn btn-outline-success" onclick="downloadProcurementDocuments('${procurement.id}')" 
                                            title="Скачать все">
                                        <i class="fas fa-download"></i>
                                    </button>
                                ` : ''}
                            </div>
                        </td>
                    </tr>
                `;
            }).join('');

            updatePagination();
            updateShowingCount();
        }

        // Класс для статуса
        function getStatusClass(status) {
            if (!status) return 'status-draft';
            
            const s = status.toLowerCase();
            if (s.includes('актив') || s.includes('open')) return 'status-active';
            if (s.includes('заверш') || s.includes('complete')) return 'status-completed';
            if (s.includes('отмен') || s.includes('cancel')) return 'status-cancelled';
            if (s.includes('чернов') || s.includes('draft')) return 'status-draft';
            return 'status-draft';
        }

        // Пагинация
        function updatePagination() {
            const totalPages = Math.ceil(filteredProcurements.length / itemsPerPage);
            const pagination = document.getElementById('pagination');
            
            if (totalPages <= 1) {
                pagination.innerHTML = '';
                return;
            }

            let paginationHTML = '';
            
            // Предыдущая
            paginationHTML += `
                <li class="page-item ${currentPage === 1 ? 'disabled' : ''}">
                    <a class="page-link" href="#" onclick="changePage(${currentPage - 1}); return false;">
                        <i class="fas fa-chevron-left"></i>
                    </a>
                </li>
            `;

            // Страницы
            for (let i = 1; i <= totalPages; i++) {
                if (i === 1 || i === totalPages || (i >= currentPage - 2 && i <= currentPage + 2)) {
                    paginationHTML += `
                        <li class="page-item ${i === currentPage ? 'active' : ''}">
                            <a class="page-link" href="#" onclick="changePage(${i}); return false;">${i}</a>
                        </li>
                    `;
                } else if (i === currentPage - 3 || i === currentPage + 3) {
                    paginationHTML += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
                }
            }

            // Следующая
            paginationHTML += `
                <li class="page-item ${currentPage === totalPages ? 'disabled' : ''}">
                    <a class="page-link" href="#" onclick="changePage(${currentPage + 1}); return false;">
                        <i class="fas fa-chevron-right"></i>
                    </a>
                </li>
            `;

            pagination.innerHTML = paginationHTML;
        }

        function changePage(page) {
            currentPage = page;
            displayProcurementsTable();
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        // Показать документы
        function showDocuments(procurementId) {
            currentProcurementId = procurementId;
            const modal = new bootstrap.Modal(document.getElementById('documentsModal'));
            
            // Берём данные из кэша (уже загруженные в памяти procurements)
            const procurement = allProcurements.find(p => p.id === procurementId || p.id === String(procurementId));
            const content = document.getElementById('documentsContent');
            
            if (!procurement) {
                content.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        Закупка не найдена в кэше
                    </div>
                `;
                return;
            }
            
            // Используем документы из кэша (БЕЗ live-fetch!)
            const documents = procurement.documents || [];
            
            if (documents.length > 0) {
                let html = `
                    <p class="text-muted mb-3">
                        <i class="fas fa-info-circle me-2"></i>
                        Найдено документов: ${documents.length} (из кэша)
                    </p>
                    <div class="documents-list">
                `;
                
                documents.forEach(doc => {
                    const iconClass = getDocumentIconClass(doc.icon || 'file');
                    const iconText = getDocumentIconText(doc.icon || 'file');
                    
                    html += `
                        <div class="document-item">
                            <div class="d-flex align-items-center">
                                <div class="file-icon ${iconClass}">
                                    <i class="fas fa-${doc.icon || 'file'}"></i>
                                </div>
                                <div class="flex-grow-1">
                                    <h6 class="mb-1">${doc.name || 'Документ'}</h6>
                                    <div class="d-flex align-items-center">
                                        <span class="badge bg-light text-dark me-2">${doc.type || 'Файл'}</span>
                                        <small class="text-muted">${doc.size || ''}</small>
                                    </div>
                                </div>
                            </div>
                            <div>
                                <button class="btn btn-sm btn-outline-primary" 
                                        onclick="downloadSingleDocument('${doc.url}', '${doc.name}')">
                                    <i class="fas fa-download"></i>
                                </button>
                            </div>
                        </div>
                    `;
                });
                
                html += '</div>';
                content.innerHTML = html;
            } else {
                content.innerHTML = `
                    <div class="text-center py-4">
                        <i class="fas fa-folder-open fa-3x text-muted mb-3"></i>
                        <h5>Документы не найдены</h5>
                        <p class="text-muted">Для этой закупки не найдено документов.</p>
                    </div>
                `;
            }
        }
        
        // Старая функция showDocuments с live-fetch оставляем как комментарий:
        /*
        OLD VERSION - REPLACED WITH CACHE-ONLY:
        function showDocuments(procurementId) {
            currentProcurementId = procurementId;
            const modal = new bootstrap.Modal(document.getElementById('documentsModal'));
            
            // Загружаем документы
            const content = document.getElementById('documentsContent');
            content.innerHTML = `
                <div class="text-center py-4">
                    <div class="spinner-border text-primary"></div>
                    <p class="mt-3">Загрузка документов...</p>
                </div>
            `;
            
            fetch(`/api/procurement/${procurementId}/documents`)
                .then(response => response.json())
                .then(data => {
                    if (data.success && data.documents.length > 0) {
                        let html = `
                            <p class="text-muted mb-3">Найдено документов: ${data.documents.length}</p>
                            <div class="documents-list">
                        `;
                        
                        data.documents.forEach(doc => {
                            const iconClass = getDocumentIconClass(doc.icon || 'file');
                            const iconText = getDocumentIconText(doc.icon || 'file');
                            
                            html += `
                                <div class="document-item">
                                    <div class="d-flex align-items-center">
                                        <div class="file-icon ${iconClass}">
                                            <i class="fas fa-${doc.icon || 'file'}"></i>
                                        </div>
                                        <div class="flex-grow-1">
                                            <h6 class="mb-1">${doc.name || 'Документ'}</h6>
                                            <div class="d-flex align-items-center">
                                                <span class="badge bg-light text-dark me-2">${doc.type || 'Файл'}</span>
                                                <small class="text-muted">${doc.size || ''}</small>
                                            </div>
                                        </div>
                                    </div>
                                    <div>
                                        <button class="btn btn-sm btn-outline-primary" 
                                                onclick="downloadSingleDocument('${doc.url}', '${doc.name}')">
                                            <i class="fas fa-download"></i>
                                        </button>
                                    </div>
                                </div>
                            `;
                        });
                        
                        html += '</div>';
                        content.innerHTML = html;
                    } else {
                        content.innerHTML = `
                            <div class="text-center py-4">
                                <i class="fas fa-folder-open fa-3x text-muted mb-3"></i>
                                <h5>Документы не найдены</h5>
                                <p class="text-muted">Для этой закупки не найдено документов.</p>
                            </div>
                        `;
                    }
                })
                .catch(error => {
                    content.innerHTML = `
                        <div class="alert alert-danger">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            Ошибка загрузки документов: ${error.message}
                        </div>
                    `;
                });
            
            // Настраиваем кнопку скачивания
            document.getElementById('downloadAllBtn').onclick = () => 
                downloadProcurementDocuments(procurementId);
            
            modal.show();
        }

        // Классы иконок документов
        function getDocumentIconClass(icon) {
            const map = {
                'file-pdf': 'pdf-icon',
                'file-word': 'word-icon',
                'file-excel': 'excel-icon',
                'file-archive': 'archive-icon'
            };
            return map[icon] || 'pdf-icon';
        }

        function getDocumentIconText(icon) {
            const map = {
                'file-pdf': 'PDF',
                'file-word': 'Word',
                'file-excel': 'Excel',
                'file-archive': 'Архив'
            };
            return map[icon] || 'Файл';
        }

        // Скачать документы закупки
        function downloadProcurementDocuments(procurementId) {
            showToast('📦 Подготовка архива...', 'info');
            window.open(`/download-procurement-documents/${procurementId}`, '_blank');
        }

        // Скачать один документ
        function downloadSingleDocument(url, name) {
            const a = document.createElement('a');
            a.href = url;
            a.download = name || 'document';
            a.target = '_blank';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            showToast('✅ Документ скачивается...', 'success');
        }

        // Экспорт в CSV
        function downloadAll() {
            showToast('📊 Подготовка CSV файла...', 'info');
            window.location.href = '/download-all';
        }

        // Тест авторизации
        function testAuth() {
            fetch('/debug-auth')
                .then(response => response.json())
                .then(data => {
                    if (data.authenticated) {
                        showToast(`✅ Авторизация успешна! Статус API: ${data.test_api_status}`, 'success');
                    } else {
                        showToast(`❌ Ошибка авторизации. Статус API: ${data.test_api_status}`, 'danger');
                    }
                })
                .catch(error => {
                    showToast('❌ Ошибка сети: ' + error.message, 'danger');
                });
        }

        // Обновление статистики
        function updateStats() {
            document.getElementById('total-count').textContent = allProcurements.length;
            document.getElementById('filtered-count').textContent = filteredProcurements.length;
            document.getElementById('table-count').textContent = filteredProcurements.length;
            
            const totalDocs = allProcurements.reduce((sum, p) => 
                sum + (p.documents ? p.documents.length : 0), 0);
            document.getElementById('documents-count').textContent = totalDocs;
            
            // Размер кэша (примерный)
            const size = JSON.stringify(allProcurements).length;
            const sizeKB = (size / 1024).toFixed(1);
            document.getElementById('cache-size').textContent = sizeKB + ' KB';
        }

        function updateShowingCount() {
            const startIndex = (currentPage - 1) * itemsPerPage + 1;
            const endIndex = Math.min(currentPage * itemsPerPage, filteredProcurements.length);
            document.getElementById('showing-count').textContent = `${startIndex}-${endIndex}`;
            document.getElementById('total-showing').textContent = filteredProcurements.length;
        }

        function updateLastUpdate() {
            const now = new Date();
            const timeStr = now.toLocaleTimeString('ru-RU');
            const dateStr = now.toLocaleDateString('ru-RU');
            document.getElementById('last-update').textContent = `${dateStr} ${timeStr}`;
        }

        // Утилиты
        function showLoading(text) {
            const overlay = document.getElementById('loadingOverlay');
            document.getElementById('loadingText').textContent = text || 'Загрузка...';
            overlay.style.display = 'flex';
        }

        function hideLoading() {
            document.getElementById('loadingOverlay').style.display = 'none';
        }

        function showToast(message, type) {
            const container = document.getElementById('toastContainer');
            const toastId = 'toast-' + Date.now();
            
            const toast = document.createElement('div');
            toast.className = `toast show bg-${type} text-white`;
            toast.innerHTML = `
                <div class="toast-body">
                    ${message}
                    <button type="button" class="btn-close btn-close-white ms-2" onclick="document.getElementById('${toastId}').remove()"></button>
                </div>
            `;
            toast.id = toastId;
            
            container.appendChild(toast);
            
            // Автоматическое удаление через 5 секунд
            setTimeout(() => {
                if (document.getElementById(toastId)) {
                    document.getElementById(toastId).remove();
                }
            }, 5000);
        }

        function updateProgress(percent, text) {
            const bar = document.getElementById('progress-bar');
            const percentEl = document.getElementById('progress-percent');
            const textEl = document.getElementById('progress-text');
            
            if (bar) bar.style.width = percent + '%';
            if (percentEl) percentEl.textContent = percent + '%';
            if (textEl) textEl.textContent = text || 'Парсинг данных...';
        }
    </script>
</body>
</html>''')
        print("📄 Создан нормальный HTML шаблон")


    # ========== НАСТРОЙКА АВТООБНОВЛЕНИЯ ==========
    logger.info("⚙️ Настраиваем автообновление реестра каждые 3 часа...")
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        func=auto_refresh_cache,
        trigger=IntervalTrigger(hours=3),
        id='auto_refresh_job',
        name='Автообновление реестра закупок',
        replace_existing=True
    )
    scheduler.start()
    
    # Останавливаем scheduler при завершении приложения
    atexit.register(lambda: scheduler.shutdown())
    logger.info("✅ Автообновление настроено и запущено!")

    # Загружаем или обновляем кэш
    if not os.path.exists(DATA_FILE):
        print("🔄 Загружаем данные через API...")
        data = fetch_procurements_from_api()
        if data:
            save_cache(data)
            print(f"✅ Кэш создан: {len(data)} записей")
        else:
            print("❌ Не удалось загрузить данные")
    else:
        data = load_cache()
        print(f"✅ Используем кэш: {len(data)} записей")

    # Настраиваем хост и порт: по умолчанию 5000 (стабильный)
    host = '0.0.0.0'

    # Подбор порта: предпочитаем переменные окружения, иначе 5000.
    def _pick_port():
        import socket
        # 1) берём явно заданный из окружения
        for key in ('PORT', 'FLASK_RUN_PORT'):
            val = os.environ.get(key)
            if val:
                try:
                    return int(val)
                except ValueError:
                    pass
        # 2) иначе пробуем 5000, при занятости ищем следующий свободный до 5010
        candidates = list(range(5000, 5011))
        for p in candidates:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    s.bind((host, p))
                    # удалось забиндить — порт свободен
                    return p
                except OSError:
                    continue
      
        return 5000


    port = 5002
    
    print("\n" + "="*80)
    print("🚀 СЕРВЕР ЗАПУЩЕН И ДОСТУПЕН!")
    print("="*80)
    
    print(f"\n✅ Сервер слушает на всех интерфейсах (host=0.0.0.0)")
    print(f"✅ Порт: {port}")
    
    # Если это Codespaces — выводим инструкцию как сделать ссылку публичной
    if os.environ.get('CODESPACES') == 'true':
        codespace_name = os.environ.get('CODESPACE_NAME', 'your-codespace')
        print(f"\n🌐 GitHub Codespaces HTTPS ссылка (автоматическая):")
        print(f"   https://{codespace_name}-{port}.preview.app.github.dev")
        
        print(f"\n📱 КАК СДЕЛАТЬ ДОСТУПНЫМ ДЛЯ ВСЕХ (с телефона, другого ПК, интернета):")
        print(f"   1. Внизу VS Code найди вкладку 'PORTS' (рядом с терминалом)")
        print(f"   2. Найди строку с портом {port}")
        print(f"   3. Правая кнопка мыши → 'Port Visibility' → 'Public'")
        print(f"   4. Появится ссылка вида: https://...{port}.preview.app.github.dev")
        print(f"   5. Скопируй эту ссылку и открой в браузере")
        print(f"   6. ГОТОВО! Сайт работает везде — на телефоне, в другом браузере, в интернете ✅")
        print(f"\n   ⚠️ ВАЖНО: Ссылка должна быть HTTPS (защищённая) и иметь статус 'Public'")
        print(f"   ⚠️ Если видишь 'Private' — измени на 'Public' (иначе ссылка не откроется)")
    else:
        print(f"\n📍 Доступ внутри контейнера:")
        print(f"   http://localhost:{port}")
        print(f"   http://127.0.0.1:{port}")
    
    print(f"\n💡 ОСНОВНЫЕ ФУНКЦИИ (используй HTTPS ссылку выше):")
    base_url = f"https://{os.environ.get('CODESPACE_NAME', 'your-codespace')}-{port}.preview.app.github.dev" if os.environ.get('CODESPACES') == 'true' else f"http://localhost:{port}"
    print(f"   🏠 Главная: {base_url}/")
    print(f"   ⚡ Быстрое обновление: {base_url}/refresh?fast=true")
    print(f"   📊 Статистика: {base_url}/admin-stats")
    print(f"   📥 Скачать CSV: {base_url}/download-all")
    
    print(f"\n🔐 Cookies ({len(COOKIES)} установлено)")
    print("="*80 + "\n")
    
    print(f"\n🚀 Запуск Flask на порту {port}...")
    
    # Запускаем без перезагрузчика, чтобы не плодить процессы и не ронять планировщик
    app.run(debug=True, host=host, port=port, threaded=True, use_reloader=False)