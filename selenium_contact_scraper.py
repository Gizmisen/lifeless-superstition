#!/usr/bin/env python3
"""
Парсинг контактов через Selenium + Chrome (JavaScript rendering).
Это последняя инстанция - если контакты загружаются JS, вот они и найдём.
"""
import sys
import time
import json
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

BASE_URL = "https://qpartners.kz"

COOKIES = [
    {"name": "_ga", "value": "GA1.1.1512509498.1758280468", "domain": "qpartners.kz"},
    {"name": "_ga_WCLLT03GTJ", "value": "GS2.1.s1765532427$o101$g1$t1765532431$j56$l0$h0", "domain": "qpartners.kz"},
    {"name": "auth", "value": "%7B%22authenticated%22%3Atrue%2C%22profile%22%3A%7B%22id%22%3A4723%2C%22first_name%22%3A%224322%22%2C%22middle_name%22%3A%2232212%22%2C%22last_name%22%3A%2232112%22%2C%22identifier%22%3A%22%22%2C%22email%22%3A%22hegime8804%40roastic.com%22%2C%22phone%22%3A%2297183802211%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22permissions%22%3A%5B%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22roles%22%3A%5B%7B%22id%22%3A3%2C%22code%22%3A%22admin%22%2C%22name%22%3A%22%D0%90%D0%B4%D0%BC%D0%B8%D0%BD%D0%B8%D1%81%D1%82%D1%80%D0%B0%D1%82%D0%BE%D1%80%20%D0%BA%D0%BE%D0%BC%D0%BF%D0%B0%D0%BD%D0%B8%D0%B8%22%7D%2C%7B%22id%22%3A4%2C%22code%22%3A%22employee%22%2C%22name%22%3A%22%D0%A1%D0%BE%D1%82%D1%80%D1%83%D0%B4%D0%BD%D0%B8%D0%BA%22%7D%2C%7B%22id%22%3A5%2C%22code%22%3A%22supplier%22%2C%22name%22%3A%22%D0%9F%D0%BE%D1%81%D1%82%D0%B0%D0%B2%D1%89%D0%B8%D0%BA%22%7D%5D%7D%5D%2C%22roles%22%3A%5B%7B%22id%22%3A1%2C%22code%22%3A%22user%22%2C%22name%22%3A%22%D0%9F%D0%BE%D0%BB%D1%8C%D0%B7%D0%BE%D0%B2%D0%B0%D1%82%D0%B5%D0%BB%D1%8C%22%7D%5D%2C%22links%22%3A%5B%5D%2C%22userCompany%22%3A%7B%22id%22%3A4794%2C%22sys_companies_units_id%22%3Anull%2C%22sys_companies_id%22%3A3950%2C%22sys_users_id%22%3A4723%2C%22position%22%3Anull%2C%22created_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22updated_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22deleted_at%22%3Anull%2C%22is_active%22%3A1%7D%7D%2C%22company%22%3A%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22identifier%22%3A%22841140012390%22%2C%22country%22%3A%22%D0%91%D0%A0%D0%A3%D0%9D%D0%95%D0%99-%D0%94%D0%90%D0%A0%D0%A3%D0%A1%D0%A1%D0%90%D0%9B%D0%90%D0%9C%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22is_customer%22%3Afalse%2C%22is_supplier%22%3Atrue%7D%2C%22token%22%3A%22244601%7CdGzJ5BRHSQt1YwRhrgBFmuijPjFOaCQFvZK31Ddi%22%7D", "domain": "qpartners.kz"},
    {"name": "i18n_redirected", "value": "ru", "domain": "qpartners.kz"},
    {"name": "token", "value": "244601%7CdGzJ5BRHSQt1YwRhrgBFmuijPjFOaCQFvZK31Ddi", "domain": "qpartners.kz"},
]

def scrape_with_selenium(trade_id):
    """Парсинг контактов с помощью Selenium и реальным браузером"""
    print(f"\n{'='*80}")
    print(f"SELENIUM ПАРСИНГ: {trade_id}")
    print(f"{'='*80}")
    
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # Без окна
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    driver = None
    try:
        driver = webdriver.Chrome(options=chrome_options)
        
        # Переходим на базовый URL сначала, чтобы установить cookies
        print("🌐 Переходим на qpartners.kz...")
        driver.get(f"{BASE_URL}/public/buys")
        time.sleep(1)
        
        # Добавляем cookies
        print("🍪 Добавляем cookies...")
        for cookie in COOKIES:
            try:
                driver.add_cookie(cookie)
            except Exception as e:
                print(f"  ⚠️ Не смог добавить cookie {cookie['name']}: {e}")
        
        # Переходим на страницу закупки
        page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
        print(f"📄 Загружаем: {page_url}")
        driver.get(page_url)
        
        # Ждём загрузки контактного блока
        print("⏳ Ждём загрузки контактов...")
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Контакты для связи')]"))
            )
        except:
            print("⚠️ Блок контактов не найден за 10 сек")
        
        time.sleep(2)  # Дополнительное время на JS-рендер
        
        # Получаем HTML после JavaScript рендера
        html = driver.page_source
        
        # Ищем контакты в отрендеренном HTML
        print("🔍 Ищу контакты в отрендеренном HTML...")
        
        # Явные текстовые поля
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', html)
        emails = [e for e in set(emails) if 'qpartners' not in e.lower()]
        
        phones = re.findall(r'\+?7\s?[\(\-]?\d{3}[\)\-]?\s?\d{3}[\-]?\d{2}[\-]?\d{2}', html)
        phones = list(set(phones))
        
        # Попытка взять текст из элементов
        try:
            contact_block = driver.find_element(By.XPATH, "//*[contains(text(), 'Контакты для связи')]/..")
            block_text = contact_block.text
            print(f"📦 Блок контактов (текст):\n{block_text}")
            
            # Извлекаем от отсюда
            contact_emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', block_text)
            contact_phones = re.findall(r'\+?7\s?[\(\-]?\d{3}[\)\-]?\s?\d{3}[\-]?\d{2}[\-]?\d{2}', block_text)
            
            emails = contact_emails or emails
            phones = contact_phones or phones
        except Exception as e:
            print(f"⚠️ Не смог получить текст блока: {e}")
        
        # Итоги
        print(f"\n✅ ИТОГИ:")
        print(f"   📧 Email'ы: {emails if emails else 'НЕ НАЙДЕНЫ'}")
        print(f"   ☎️ Телефоны: {phones if phones else 'НЕ НАЙДЕНЫ'}")
        
        # Сохраняем HTML для ручного анализа
        with open(f"/tmp/selenium_{trade_id}.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"\n💾 HTML сохранён в /tmp/selenium_{trade_id}.html")
        
        return {'emails': emails, 'phones': phones}
        
    except Exception as e:
        print(f"❌ ОШИБКА Selenium: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        if driver:
            driver.quit()


if __name__ == '__main__':
    trade_ids = sys.argv[1:] if len(sys.argv) > 1 else ['11222']
    
    for tid in trade_ids:
        try:
            scrape_with_selenium(tid)
            time.sleep(1)
        except Exception as e:
            print(f"Failed for {tid}: {e}")
