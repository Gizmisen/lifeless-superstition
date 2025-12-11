#!/usr/bin/env python3
"""
Скрипт для пересчета категорий закупок из HTML страниц qpartners.kz
Заново парсит каждую закупку и извлекает РЕАЛЬНЫЕ категории
"""

import json
import requests
import time
from bs4 import BeautifulSoup
from urllib.parse import urljoin, unquote
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_URL = 'https://qpartners.kz'
DATA_FILE = 'procurements_cache.json'

# Cookies
COOKIES = {
    'i18n_redirected': 'ru',
    '_ga': 'GA1.1.1512509498.1758280468',
    'auth': '%7B%22authenticated%22%3Atrue%2C%22sessionId%22%3A%22b0f8e1f0-e7d1-4e42-8e0a-8f1f7e1f7e1f%22%2C%22token%22%3A%22eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9%22%7D'
}

session = requests.Session()
session.cookies.update(COOKIES)
session.verify = False

def extract_category_from_page(trade_id):
    """Извлекает реальную категорию закупки из HTML страницы"""
    try:
        page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
        logger.info(f"🔍 Парсю категорию для закупки {trade_id}...")
        
        response = session.get(page_url, timeout=15)
        if response.status_code != 200:
            logger.warning(f"  ⚠️ Статус {response.status_code}")
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Вариант 1: ищем в элементах с классами "category" или "classification"
        for elem in soup.find_all(['div', 'span', 'p'], class_=re.compile(r'categor|type|classif', re.I)):
            text = elem.get_text(strip=True)
            if text and 3 < len(text) < 200 and not any(len(word) > 100 for word in text.split()):
                logger.info(f"  ✅ Найдено в class элементе: {text}")
                return text
        
        # Вариант 2: ищем в таблицах (часто там "Категория: Услуги")
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    header = cells[0].get_text(strip=True).lower()
                    if 'категор' in header or 'classif' in header or 'тип' in header:
                        value = cells[1].get_text(strip=True)
                        if value and 3 < len(value) < 200:
                            logger.info(f"  ✅ Найдено в таблице: {value}")
                            return value
        
        # Вариант 3: ищем любой select с selected option
        for select in soup.find_all('select'):
            selected = select.find('option', selected=True)
            if selected:
                text = selected.get_text(strip=True)
                select_label = select.get('name', '').lower() + select.get('id', '').lower()
                if 'categor' in select_label or 'class' in select_label:
                    if text and 3 < len(text) < 200:
                        logger.info(f"  ✅ Найдено в select: {text}")
                        return text
        
        # Вариант 4: ищем хлебные крошки (breadcrumb) - часто там категория
        breadcrumbs = soup.find_all(['nav', 'ol', 'ul'], class_=re.compile(r'breadcrumb', re.I))
        for bc in breadcrumbs:
            links = bc.find_all('a')
            if len(links) >= 2:
                # Вторая ссылка часто - это категория
                text = links[1].get_text(strip=True)
                if text and 3 < len(text) < 200:
                    logger.info(f"  ✅ Найдено в breadcrumb: {text}")
                    return text
        
        logger.info(f"  ❌ Категория не найдена")
        return None
        
    except Exception as e:
        logger.warning(f"  ❌ Ошибка: {e}")
        return None


def main():
    print("=" * 80)
    print("🔄 ПЕРЕСЧЕТ КАТЕГОРИЙ ЗАКУПОК")
    print("=" * 80)
    
    # Загружаем текущий кэш
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            procurements = json.load(f)
        logger.info(f"\n✅ Загружено {len(procurements)} закупок из кэша")
    except FileNotFoundError:
        logger.error(f"❌ Файл {DATA_FILE} не найден!")
        return
    
    print("\n" + "=" * 80)
    print("📊 ДО ПЕРЕСЧЕТА:")
    print("=" * 80)
    
    # Статистика ДО
    unique_cats_before = set(p.get('category', 'NONE') for p in procurements)
    print(f"Уникальных категорий: {len(unique_cats_before)}")
    for cat in sorted(unique_cats_before):
        count = sum(1 for p in procurements if p.get('category') == cat)
        print(f"  • {cat}: {count} закупок")
    
    # Пересчитываем категории
    print("\n" + "=" * 80)
    print("🔄 НАЧИНАЮ ПЕРЕСЧЕТ...")
    print("=" * 80)
    
    updated = 0
    skipped = 0
    failed = 0
    
    for i, procurement in enumerate(procurements):
        trade_id = procurement.get('id')
        old_category = procurement.get('category', 'NONE')
        
        logger.info(f"\n[{i+1}/{len(procurements)}] Обработка {trade_id}...")
        
        # Парсим новую категорию
        new_category = extract_category_from_page(trade_id)
        
        if new_category:
            if old_category != new_category:
                logger.info(f"  📝 Изменение: '{old_category}' → '{new_category}'")
                procurement['category'] = new_category
                updated += 1
            else:
                logger.info(f"  ✅ Уже имеет категорию: {old_category}")
                skipped += 1
        else:
            logger.warning(f"  ❌ Категория не найдена, оставляю: {old_category}")
            failed += 1
        
        # Задержка между запросами (защита от блокировки)
        time.sleep(0.3)
    
    # Статистика ПОСЛЕ
    print("\n" + "=" * 80)
    print("📊 ПОСЛЕ ПЕРЕСЧЕТА:")
    print("=" * 80)
    
    unique_cats_after = set(p.get('category', 'NONE') for p in procurements)
    print(f"Уникальных категорий: {len(unique_cats_after)}")
    for cat in sorted(unique_cats_after):
        count = sum(1 for p in procurements if p.get('category') == cat)
        print(f"  • {cat}: {count} закупок")
    
    print("\n" + "=" * 80)
    print(f"📈 ИТОГИ:")
    print("=" * 80)
    print(f"✅ Обновлено: {updated} закупок")
    print(f"⏭️  Уже с категориями: {skipped} закупок")
    print(f"❌ Не удалось найти: {failed} закупок")
    
    # Сохраняем обновленный кэш
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(procurements, f, ensure_ascii=False, indent=2)
        logger.info(f"\n✅ Обновленный кэш сохранен в {DATA_FILE}")
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения кэша: {e}")
        return
    
    print("\n" + "=" * 80)
    print("✨ ГОТОВО! Перезапусти сервер чтобы увидеть новые категории")
    print("=" * 80)

if __name__ == '__main__':
    main()
