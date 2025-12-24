#!/usr/bin/env python3
"""
Тестовый скрипт для проверки парсинга контактов.
Помогает отладить, какие контакты парсятся с конкретной закупки.
"""

import sys
import requests
from bs4 import BeautifulSoup
import re
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Отключаем SSL предупреждения
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://qpartners.kz"
API_BASE_URL = "https://api.qpartners.kz"

def test_contacts_parsing(trade_id):
    """Тестируем парсинг контактов для конкретной закупки"""
    
    print(f"\n{'='*80}")
    print(f"🔍 ТЕСТИРОВАНИЕ ПАРСИНГА КОНТАКТОВ ДЛЯ ЗАКУПКИ #{trade_id}")
    print(f"{'='*80}\n")
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
        'Referer': 'https://qpartners.kz/',
        'Origin': 'https://qpartners.kz',
    })
    session.verify = False
    
    page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
    print(f"📍 URL: {page_url}\n")
    
    try:
        resp = session.get(page_url, timeout=15)
        print(f"✅ Статус ответа: {resp.status_code}")
        print(f"📏 Размер страницы: {len(resp.text)} байт\n")
        
        if resp.status_code != 200:
            print(f"❌ Ошибка: не удалось получить страницу")
            return
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        all_text = soup.get_text(separator='\n', strip=True)
        
        # Ищем "Контакты для связи"
        print("🔍 ПОИСК 'КОНТАКТЫ ДЛЯ СВЯЗИ'")
        print("-" * 80)
        if 'контакты для связи' in all_text.lower():
            print("✅ Фраза 'Контакты для связи' НАЙДЕНА на странице")
            idx = all_text.lower().find('контакты для связи')
            snippet = all_text[idx:idx+500]
            print(f"\n📄 Контекст вокруг:\n{snippet}\n")
        else:
            print("❌ Фраза 'Контакты для связи' НЕ НАЙДЕНА\n")
        
        # Ищем все email
        print("📧 ПОИСК EMAIL")
        print("-" * 80)
        all_emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', all_text)
        if all_emails:
            print(f"✅ Найдено {len(all_emails)} email:")
            for email in all_emails[:5]:
                is_valid = 'qpartners' not in email.lower() and 'support' not in email.lower()
                marker = "✓ ВАЛИДНЫЙ" if is_valid else "✗ фильтруется"
                print(f"   • {email} [{marker}]")
        else:
            print("❌ Email НЕ найдены\n")
        
        # Ищем все телефоны
        print("\n☎️  ПОИСК ТЕЛЕФОНОВ")
        print("-" * 80)
        all_phones = re.findall(
            r'\+?7\s?[\(\-]?\d{3}[\)\-]?\s?\d{3}[\-]?\d{2}[\-]?\d{2}|\+?7[\s\-]?\(?\d{3}\)?[\s\-]?\d{2,3}[\s\-]?\d{2}[\s\-]?\d{2}',
            all_text
        )
        if all_phones:
            print(f"✅ Найдено {len(all_phones)} телефонов:")
            for phone in all_phones[:5]:
                print(f"   • {phone}")
        else:
            print("❌ Телефоны НЕ найдены\n")
        
        # Ищем имена (заглавные буквы)
        print("\n👤 ПОИСК ИМЁН")
        print("-" * 80)
        all_names = re.findall(r'\b([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?)\b', all_text)
        if all_names:
            print(f"✅ Найдено {len(all_names)} потенциальных имён:")
            for name in all_names[:5]:
                print(f"   • {name}")
        else:
            print("❌ Имена НЕ найдены\n")
        
        # Проверяем контактные блоки
        print("\n📦 ПОИСК КОНТАКТНЫХ БЛОКОВ")
        print("-" * 80)
        
        contact_blocks = []
        for elem in soup.find_all(['div', 'section', 'article', 'p']):
            elem_text = elem.get_text(separator=' ', strip=True)
            email_count = len(re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', elem_text))
            phone_count = len(re.findall(r'\+?7[\s\-]?\(?\d{3}\)?[\s\-]?\d{2,3}[\s\-]?\d{2}[\s\-]?\d{2}', elem_text))
            
            if (email_count > 0 or phone_count > 0) and 50 < len(elem_text) < 2000:
                contact_blocks.append({
                    'tag': elem.name,
                    'class': ' '.join(elem.get('class', [])),
                    'text_len': len(elem_text),
                    'emails': email_count,
                    'phones': phone_count,
                    'text': elem_text[:200]
                })
        
        if contact_blocks:
            print(f"✅ Найдено {len(contact_blocks)} потенциальных контактных блоков:")
            for i, block in enumerate(contact_blocks[:3], 1):
                print(f"\n   [{i}] Тег: <{block['tag']}> class='{block['class']}'")
                print(f"       Размер: {block['text_len']} символов")
                print(f"       Email: {block['emails']}, Телефон: {block['phones']}")
                print(f"       Текст: {block['text']}...")
        else:
            print("❌ Контактные блоки НЕ найдены\n")
        
        # Вызываем API для проверки
        print(f"\n🌐 ПРОВЕРКА ЧЕРЕЗ API")
        print("-" * 80)
        api_resp = session.get(
            f"http://localhost:5001/debug/contacts/{trade_id}",
            timeout=15
        )
        if api_resp.status_code == 200:
            data = api_resp.json()
            print(f"✅ API ответил успешно")
            print(f"\n📋 РАСПАРСЕННЫЕ КОНТАКТЫ:")
            print(f"   Имя: {data.get('parsed_contacts', {}).get('name')}")
            print(f"   Email: {data.get('parsed_contacts', {}).get('email')}")
            print(f"   Телефон: {data.get('parsed_contacts', {}).get('phone')}")
        else:
            print(f"❌ API ошибка: {api_resp.status_code}")
        
        print(f"\n{'='*80}\n")
        
    except Exception as e:
        print(f"❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    # Используем первый аргумент как ID закупки или берём тестовый
    trade_id = sys.argv[1] if len(sys.argv) > 1 else "1"
    test_contacts_parsing(trade_id)
