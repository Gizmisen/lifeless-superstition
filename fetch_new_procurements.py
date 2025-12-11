#!/usr/bin/env python3
"""
Загрузка новых закупок с правильной категоризацией через API.
"""

import requests
import warnings
import json
import time
import logging
from bs4 import BeautifulSoup
from category_normalizer import normalize_category

warnings.filterwarnings('ignore')
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

COOKIES = {
    'i18n_redirected': 'ru',
    '_ga': 'GA1.1.1512509498.1758280468',
    'auth': '%7B%22authenticated%22%3Atrue%7D'
}

def format_date(date_str):
    """Преобразует дату в формат DD.MM.YYYY HH:MM."""
    if not date_str:
        return ""
    
    try:
        # Формат: YYYY-MM-DD HH:MM:SS
        if ' ' in date_str:
            date_part, time_part = date_str.split(' ')
            year, month, day = date_part.split('-')
            hour, minute, _ = time_part.split(':')
            return f"{day}.{month}.{year} {hour}:{minute}"
    except:
        pass
    
    return date_str


def fetch_new_procurements(pages=13):
    """Загружает новые закупки (13 страниц = 250 закупок)."""
    
    session = requests.Session()
    session.verify = False
    session.cookies.update(COOKIES)
    
    # Load category mapping from inferred_category_map.json
    category_map = {}
    try:
        with open('/workspaces/codespaces-flask/inferred_category_map.json', 'r') as f:
            raw_map = json.load(f)
            for cid_str, info in raw_map.items():
                cid = int(cid_str) if cid_str.isdigit() else cid_str
                category_map[cid] = info.get('final_name', 'Прочее')
    except Exception as e:
        logger.warning(f"Cannot load category map: {e}")
    
    all_procurements = []
    logger.info(f"🔄 Загружаю {pages} страниц новых закупок...\n")
    
    for page in range(1, pages + 1):
        url = f"https://api.qpartners.kz/api/public/trade/buys?page={page}&per_page=20"
        
        try:
            response = session.get(url, timeout=10)
            
            if response.status_code != 200:
                logger.warning(f"❌ Страница {page}: статус {response.status_code}")
                continue
            
            data = response.json()
            buys = data.get('data', [])
            
            logger.info(f"📄 Страница {page}: загружено {len(buys)} закупок")
            
            for buy in buys:
                try:
                    # Определяю категорию по категории из категории ID и мап
                    category_id = buy.get('ref_submissions_categories_id')
                    if category_id and category_id in category_map:
                        category = category_map[category_id]
                    else:
                        category = "Прочее"
                    
                    # Форматирую сумму
                    amount = buy.get('amount', 0)
                    if amount:
                        # Форматирую как "1,234,567 USD"
                        currency = buy.get('ref_currencies_code', 'KZT')
                        amount_str = f"{amount:,.0f} {currency}"
                    else:
                        amount_str = "Не указано"
                    
                    procurement = {
                        'id': str(buy['id']),
                        'number': buy.get('number'),
                        'title': buy.get('name', ''),
                        'amount': amount_str,
                        'raw_amount': float(amount) if amount else 0,
                        'start_date': format_date(buy.get('started_at', '')),
                        'end_date': format_date(buy.get('closed_at', '')),
                        'status': buy.get('status', {}).get('name', 'Неизвестно'),
                        'method': buy.get('method', {}).get('name', 'Тендер'),
                        'organizer': buy.get('company', {}).get('name', ''),
                        'category': normalize_category(category),
                        'link': f"https://qpartners.kz/ru/public/trade/buys/{buy['id']}",
                        'description': buy.get('description', ''),
                        'documents': [],
                        'full_details': {}
                    }
                    
                    all_procurements.append(procurement)
                    
                except Exception as e:
                    logger.warning(f"⚠️  Ошибка обработки закупки: {e}")
            
            time.sleep(0.5)  # Пауза между запросами
            
        except Exception as e:
            logger.warning(f"❌ Ошибка при загрузке страницы {page}: {e}")
    
    return all_procurements


def main():
    logger.info("\n" + "=" * 70)
    logger.info("🔄 ЗАГРУЗКА НОВЫХ ЗАКУПОК С ПРАВИЛЬНОЙ КАТЕГОРИЗАЦИЕЙ")
    logger.info("=" * 70 + "\n")
    
    procurements = fetch_new_procurements(pages=13)
    
    logger.info(f"\n✅ Загружено всего: {len(procurements)} закупок\n")
    
    # Анализирую категории
    categories = {}
    for proc in procurements:
        cat = proc.get('category', 'Прочее')
        categories[cat] = categories.get(cat, 0) + 1
    
    logger.info("📋 РАСПРЕДЕЛЕНИЕ ПО КАТЕГОРИЯМ:")
    for cat in sorted(categories.keys()):
        logger.info(f"  • {cat}: {categories[cat]} закупок")
    
    logger.info(f"\n💾 Сохраняю в procurements_cache.json...")
    
    with open('/workspaces/codespaces-flask/procurements_cache.json', 'w') as f:
        json.dump(procurements, f, indent=2, ensure_ascii=False)
    
    logger.info(f"✅ ГОТОВО!\n")


if __name__ == '__main__':
    main()
