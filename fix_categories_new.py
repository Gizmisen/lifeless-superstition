#!/usr/bin/env python3
"""
Обновление кэша закупок с корректной категоризацией.
Загружает ТЕ ЖЕ 250 закупок, но обновляет их с новыми данными и категориями.
"""

import requests
import warnings
import json
import time
import logging
from bs4 import BeautifulSoup
from urllib.parse import unquote

warnings.filterwarnings('ignore')
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:\n%(message)s')
logger = logging.getLogger(__name__)

COOKIES = {
    'i18n_redirected': 'ru',
    '_ga': 'GA1.1.1512509498.1758280468',
    'auth': '%7B%22authenticated%22%3Atrue%7D'
}

def fetch_category_from_html(trade_id):
    """Извлекает категорию из HTML страницы закупки."""
    try:
        url = f"https://qpartners.kz/ru/public/trade/buys/{trade_id}"
        session = requests.Session()
        session.verify = False
        session.cookies.update(COOKIES)
        
        response = session.get(url, timeout=10)
        
        if response.status_code == 404:
            return "Прочее"  # Старая закупка больше не доступна
        
        if response.status_code != 200:
            return "Прочее"
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Попытка 1: Ищем в элементе с классом *category*
        for elem in soup.find_all(True):
            if elem.get('class'):
                classes = ' '.join(elem.get('class', []))
                if 'category' in classes.lower():
                    text = elem.get_text(strip=True)
                    if text and len(text) > 2:
                        return text
        
        # Попытка 2: Ищем в таблице "Детали" или "Категория"
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True).lower()
                    if 'категория' in label or 'категорий' in label:
                        value = cells[1].get_text(strip=True)
                        if value:
                            return value
        
        # Попытка 3: Ищем в breadcrumbs
        breadcrumb = soup.find('nav', {'aria-label': 'breadcrumb'})
        if breadcrumb:
            items = breadcrumb.find_all('li')
            # Обычно структура: Home > Категория > Подкатегория > Закупка
            if len(items) >= 2:
                category_text = items[1].get_text(strip=True)
                if category_text and 'home' not in category_text.lower():
                    return category_text
        
        # Попытка 4: Ищем в div с информацией
        info_sections = soup.find_all('div', class_=lambda x: x and 'info' in x.lower())
        for section in info_sections:
            text = section.get_text()
            if 'категория' in text.lower():
                # Извлекаем текст после "категория"
                lines = text.split('\n')
                for i, line in enumerate(lines):
                    if 'категория' in line.lower() and i + 1 < len(lines):
                        candidate = lines[i + 1].strip()
                        if candidate and len(candidate) > 2:
                            return candidate
        
        return "Прочее"
        
    except Exception as e:
        logger.warning(f"  Ошибка при парсинге HTML: {e}")
        return "Прочее"


def load_cache():
    """Загружает текущий кэш."""
    try:
        with open('/workspaces/codespaces-flask/procurements_cache.json', 'r') as f:
            return json.load(f)
    except:
        return []


def save_cache(procurements):
    """Сохраняет обновленный кэш."""
    with open('/workspaces/codespaces-flask/procurements_cache.json', 'w') as f:
        json.dump(procurements, f, indent=2, ensure_ascii=False)


def main():
    logger.info("\n🔄 ОБНОВЛЕНИЕ КЭШ С НОВЫМИ КАТЕГОРИЯМИ")
    logger.info("=" * 60)
    
    # Загружаю текущий кэш
    procurements = load_cache()
    logger.info(f"\n✅ Загружено {len(procurements)} закупок из кэша\n")
    
    # Подсчёт категорий ДО
    categories_before = {}
    for proc in procurements:
        cat = proc.get('category', 'Прочее')
        categories_before[cat] = categories_before.get(cat, 0) + 1
    
    logger.info(f"📋 КАТЕГОРИИ ДО обновления:")
    for cat in sorted(categories_before.keys()):
        logger.info(f"  • {cat}: {categories_before[cat]} закупок")
    
    # Обновляю категории
    logger.info(f"\n🔄 ОБНОВЛЯЮ КАТЕГОРИИ для {len(procurements)} закупок...\n")
    
    updated = 0
    for idx, proc in enumerate(procurements, 1):
        trade_id = proc['id']
        old_category = proc.get('category', 'Прочее')
        
        # Пытаюсь получить категорию
        new_category = fetch_category_from_html(trade_id)
        
        if new_category != old_category:
            logger.info(f"[{idx}/{len(procurements)}] {trade_id}: '{old_category}' → '{new_category}'")
            proc['category'] = new_category
            updated += 1
        
        # Пауза между запросами
        time.sleep(0.3)
    
    # Подсчёт категорий ПОСЛЕ
    categories_after = {}
    for proc in procurements:
        cat = proc.get('category', 'Прочее')
        categories_after[cat] = categories_after.get(cat, 0) + 1
    
    logger.info(f"\n✅ ОБНОВЛЕНО категорий: {updated}/{len(procurements)}")
    
    logger.info(f"\n📋 КАТЕГОРИИ ПОСЛЕ обновления:")
    for cat in sorted(categories_after.keys()):
        logger.info(f"  • {cat}: {categories_after[cat]} закупок")
    
    # Сохраняю
    save_cache(procurements)
    logger.info(f"\n💾 Кэш сохранён в procurements_cache.json")
    logger.info("✅ ВСЁ ГОТОВО!\n")


if __name__ == '__main__':
    main()
