#!/usr/bin/env python3
"""
Playwright-based contact scraper for qpartners.kz
Renders JS и извлекает контактные данные после выполнения скриптов браузера
"""
import asyncio
import json
import re
from playwright.async_api import async_playwright

COOKIES = {
    "_ga": "GA1.1.1512509498.1758280468",
    "_ga_WCLLT03GTJ": "GS2.1.s1765532427$o101$g1$t1765532431$j56$l0$h0",
    "auth": "%7B%22authenticated%22%3Atrue%2C%22profile%22%3A%7B%22id%22%3A4723%2C%22first_name%22%3A%224322%22%2C%22middle_name%22%3A%2232212%22%2C%22last_name%22%3A%2232112%22%2C%22identifier%22%3A%22%22%2C%22email%22%3A%22hegime8804%40roastic.com%22%2C%22phone%22%3A%2297183802211%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22permissions%22%3A%5B%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22roles%22%3A%5B%7B%22id%22%3A3%2C%22code%22%3A%22admin%22%2C%22name%22%3A%22%D0%90%D0%B4%D0%BC%D0%B8%D0%BD%D0%B8%D1%81%D1%82%D1%80%D0%B0%D1%82%D0%BE%D1%80%20%D0%BA%D0%BE%D0%BC%D0%BF%D0%B0%D0%BD%D0%B8%D0%B8%22%7D%2C%7B%22id%22%3A4%2C%22code%22%3A%22employee%22%2C%22name%22%3A%22%D0%A1%D0%BE%D1%82%D1%80%D1%83%D0%B4%D0%BD%D0%B8%D0%BA%22%7D%2C%7B%22id%22%3A5%2C%22code%22%3A%22supplier%22%2C%22name%22%3A%22%D0%9F%D0%BE%D1%81%D1%82%D0%B0%D0%B2%D1%89%D0%B8%D0%BA%22%7D%5D%7D%5D%2C%22roles%22%3A%5B%7B%22id%22%3A1%2C%22code%22%3A%22user%22%2C%22name%22%3A%22%D0%9F%D0%BE%D0%BB%D1%8C%D0%B7%D0%BE%D0%B2%D0%B0%D1%82%D0%B5%D0%BB%D1%8C%22%7D%5D%2C%22links%22%3A%5B%5D%2C%22userCompany%22%3A%7B%22id%22%3A4794%2C%22sys_companies_units_id%22%3Anull%2C%22sys_companies_id%22%3A3950%2C%22sys_users_id%22%3A4723%2C%22position%22%3Anull%2C%22created_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22updated_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22deleted_at%22%3Anull%2C%22is_active%22%3A1%7D%7D%2C%22company%22%3A%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22identifier%22%3A%22841140012390%22%2C%22country%22%3A%22%D0%91%D0%A0%D0%A3%D0%9D%D0%95%D0%99-%D0%94%D0%90%D0%A0%D0%A3%D0%A1%D0%A1%D0%90%D0%9B%D0%90%D0%9C%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22is_customer%22%3Afalse%2C%22is_supplier%22%3Atrue%7D%2C%22token%22%3A%22244601%7CdGzJ5BRHSQt1YwRhrgBFmuijPjFOaCQFvZK31Ddi%22%7D",
    "i18n_redirected": "ru",
    "token": "244601%7CdGzJ5BRHSQt1YwRhrgBFmuijPjFOaCQFvZK31Ddi"
}


async def scrape_contacts(trade_id):
    """Scrape contacts for a single trade ID using Playwright (with JS rendering)"""
    url = f'https://qpartners.kz/public/buys/show/{trade_id}'
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(ignore_https_errors=True)
        
        # Add cookies
        cookies_list = []
        for key, value in COOKIES.items():
            cookies_list.append({
                'name': key,
                'value': value,
                'domain': 'qpartners.kz',
                'path': '/'
            })
        await context.add_cookies(cookies_list)
        
        page = await context.new_page()
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        try:
            print(f"🌐 Загружаю страницу {url}...")
            await page.goto(url, wait_until='networkidle', timeout=30000)
            
            # Ждём рендеринга контактных данных (максимум 5 сек)
            print("⏳ Жду рендеринга контактов...")
            try:
                await page.wait_for_selector('text=Контакты для связи', timeout=5000)
            except:
                print("⚠️  Блок контактов не найден за 5 сек")
            
            # Получаем HTML после JS-рендеринга
            content = await page.content()
            
            # Ищем контактные данные
            contacts = extract_contacts_from_html(content)
            
            # Также пытаемся получить через JS-переменные
            js_data = await page.evaluate('''() => {
                const result = {
                    window_data: {},
                    text_content: document.body.innerText
                };
                // Проверяем window переменные
                if (window.__INITIAL_STATE__) result.window_data.__INITIAL_STATE__ = window.__INITIAL_STATE__;
                if (window.__DATA__) result.window_data.__DATA__ = window.__DATA__;
                if (window.__data__) result.window_data.__data__ = window.__data__;
                return result;
            }''')
            
            print(f"\n✅ Получены контакты для ID {trade_id}:")
            print(f"  📧 Email: {contacts['email']}")
            print(f"  📱 Телефон: {contacts['phone']}")
            print(f"  👤 Имя: {contacts['name']}")
            
            return {
                'trade_id': trade_id,
                'url': url,
                'contacts': contacts,
                'js_available': bool(js_data.get('window_data')),
                'status': 'success'
            }
            
        except Exception as e:
            print(f"❌ Ошибка для ID {trade_id}: {e}")
            return {
                'trade_id': trade_id,
                'error': str(e),
                'status': 'error'
            }
        finally:
            await browser.close()


def extract_contacts_from_html(html):
    """Extract contacts from HTML using regex patterns"""
    contacts = {
        'email': 'Не указано',
        'phone': 'Не указано',
        'name': 'Не указано'
    }
    
    # Ищем блок "Контакты для связи"
    contacts_block_match = re.search(
        r'Контакты для связи.*?(?=Документы|$)',
        html,
        re.DOTALL | re.IGNORECASE
    )
    
    if contacts_block_match:
        block = contacts_block_match.group(0)
        
        # Email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', block)
        if email_match:
            email = email_match.group(0)
            if 'qpartners' not in email.lower() and 'support' not in email.lower():
                contacts['email'] = email
        
        # Phone
        phone_match = re.search(r'(?:\+7|\+380|8)[\s\-\(]?\d{3}[\s\-\)]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}', block)
        if phone_match:
            contacts['phone'] = phone_match.group(0)
        
        # Name (Капитализированные слова или рядом с "Контактное лицо:")
        name_match = re.search(r'(?:Контактное лицо|ФИО|Имя)[\s:]*([А-Яа-яЁё\s]+?)(?:<|$|\n)', block)
        if name_match:
            name = name_match.group(1).strip()
            if len(name) > 2:
                contacts['name'] = name
    
    return contacts


async def main():
    import sys
    trade_ids = sys.argv[1:] if len(sys.argv) > 1 else ['11222', '11215', '11213']
    
    print(f"🚀 Playwright Contact Scraper")
    print(f"📝 IDs для обработки: {trade_ids}\n")
    
    results = []
    for trade_id in trade_ids:
        result = await scrape_contacts(trade_id)
        results.append(result)
        print()
    
    # Сохраняем результаты
    with open('/tmp/playwright_contacts.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Результаты сохранены в /tmp/playwright_contacts.json")


if __name__ == '__main__':
    asyncio.run(main())
