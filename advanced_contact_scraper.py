#!/usr/bin/env python3
"""
Advanced contact scraper - ищет контакты с кликом на потенциальные кнопки
и длительным ожиданием JS-компонентов
"""
import asyncio
import json
import re
from playwright.async_api import async_playwright

COOKIES = {
    "token": "245010%7COB4lgGhc5b6f4o0UF3vGl06Udjcufbv7wNOxmD1a",
    "auth": "%7B%22authenticated%22%3Atrue%2C%22profile%22%3A%7B%22id%22%3A4723%2C%22first_name%22%3A%224322%22%2C%22middle_name%22%3A%2232212%22%2C%22last_name%22%3A%2232112%22%2C%22identifier%22%3A%22%22%2C%22email%22%3A%22hegime8804%40roastic.com%22%2C%22phone%22%3A%2297183802211%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22permissions%22%3A%5B%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22roles%22%3A%5B%7B%22id%22%3A3%2C%22code%22%3A%22admin%22%2C%22name%22%3A%22%D0%90%D0%B4%D0%BC%D0%B8%D0%BD%D0%B8%D1%81%D1%82%D1%80%D0%B0%D1%82%D0%BE%D1%80%20%D0%BA%D0%BE%D0%BC%D0%BF%D0%B0%D0%BD%D0%B8%D0%B8%22%7D%2C%7B%22id%22%3A4%2C%22code%22%3A%22employee%22%2C%22name%22%3A%22%D0%A1%D0%BE%D1%82%D1%80%D1%83%D0%B4%D0%BD%D0%B8%D0%BA%22%7D%2C%7B%22id%22%3A5%2C%22code%22%3A%22supplier%22%2C%22name%22%3A%22%D0%9F%D0%BE%D1%81%D1%82%D0%B0%D0%B2%D1%89%D0%B8%D0%BA%22%7D%5D%7D%5D%2C%22roles%22%3A%5B%7B%22id%22%3A1%2C%22code%22%3A%22user%22%2C%22name%22%3A%22%D0%9F%D0%BE%D0%BB%D1%8C%D0%B7%D0%BE%D0%B2%D0%B0%D1%82%D0%B5%D0%BB%D1%8C%22%7D%5D%2C%22links%22%3A%5B%5D%2C%22userCompany%22%3A%7B%22id%22%3A4794%2C%22sys_companies_units_id%22%3Anull%2C%22sys_companies_id%22%3A3950%2C%22sys_users_id%22%3A4723%2C%22position%22%3Anull%2C%22created_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22updated_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22deleted_at%22%3Anull%2C%22is_active%22%3A1%7D%7D%2C%22company%22%3A%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22identifier%22%3A%22841140012390%22%2C%22country%22%3A%22%D0%91%D0%A0%D0%A3%D0%9D%D0%95%D0%99-%D0%94%D0%90%D0%A0%D0%A3%D0%A1%D0%A1%D0%90%D0%9B%D0%90%D0%9C%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22is_customer%22%3Afalse%2C%22is_supplier%22%3Atrue%7D%2C%22token%22%3A%22245010%7COB4lgGhc5b6f4o0UF3vGl06Udjcufbv7wNOxmD1a%22%7D",
    "i18n_redirected": "ru",
    "_ga": "GA1.1.1512509498.1758280468",
    "_ga_WCLLT03GTJ": "GS2.1.s1765532427$o101$g1$t1765533174$j60$l0$h0"
}


async def scrape_with_clicks(trade_id):
    """Scrape контакты с кликами на кнопки"""
    url = f'https://qpartners.kz/public/buys/show/{trade_id}'
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(ignore_https_errors=True)
        
        # Add cookies
        cookies_list = [
            {'name': k, 'value': v, 'domain': 'qpartners.kz', 'path': '/'}
            for k, v in COOKIES.items()
        ]
        await context.add_cookies(cookies_list)
        
        page = await context.new_page()
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        print(f"🌐 Загружаю {url}...")
        await page.goto(url, wait_until='networkidle', timeout=30000)
        
        # Ждём базовой загрузки
        await page.wait_for_timeout(5000)
        
        # Ищем и кликаем на кнопки типа "Показать", "Развернуть", "Показать контакты"
        click_selectors = [
            'button:has-text("Показать")',
            'button:has-text("показать")',
            'button:has-text("Контакты")',
            'button:has-text("контакты")',
            'a:has-text("Показать")',
            '[data-testid*="contact"]',
            '.expand-contacts',
            '.show-contacts',
        ]
        
        print("🔍 Ищу кнопки для раскрытия контактов...")
        buttons_clicked = 0
        for selector in click_selectors:
            try:
                elements = await page.query_selector_all(selector)
                for elem in elements:
                    try:
                        await elem.click()
                        buttons_clicked += 1
                        print(f"  ✅ Кликнул: {selector}")
                        await page.wait_for_timeout(1000)
                    except:
                        pass
            except:
                pass
        
        if buttons_clicked == 0:
            print("  ⚠️ Кнопки не найдены, продолжаю ждать...")
        
        # Ждём 20 сек для динамической загрузки
        print("⏳ Жду 20 сек для загрузки контактов...")
        for i in range(20):
            await page.wait_for_timeout(1000)
            # Проверяем, есть ли контактные данные
            text = await page.evaluate('() => document.body.innerText')
            if re.search(r'\d{2,3}[\s\-]\d{3}[\s\-]\d{2}[\s\-]\d{2}', text):  # телефон
                print(f"  ✅ Найден телефон на секунде {i+1}")
                break
        
        # Получаем финальный HTML
        html = await page.content()
        text = await page.evaluate('() => document.body.innerText')
        
        # Ищем контакты в тексте
        emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        phones = re.findall(r'(?:\+7|\+380|8)[\s\-]?\(?\d{3}[\s\-\)]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}', text)
        names = re.findall(r'^([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+)$', text, re.MULTILINE)
        
        print(f"\n📊 РЕЗУЛЬТАТЫ для ID {trade_id}:")
        print(f"  📧 Emails: {emails[:5] if emails else 'не найдены'}")
        print(f"  📱 Phones: {phones[:5] if phones else 'не найдены'}")
        print(f"  👤 Names: {names[:5] if names else 'не найдены'}")
        
        # Ищем блок "Контакты для связи"
        contacts_idx = text.find('Контакты для связи')
        if contacts_idx >= 0:
            print(f"\n✅ 'Контакты для связи' НАЙДЕНО!")
            snippet = text[contacts_idx:contacts_idx+500]
            print(f"Фрагмент:\n{snippet}")
        else:
            print(f"\n❌ 'Контакты для связи' не найдено в innerText")
        
        # Сохраняем HTML
        with open(f'/tmp/advanced_scrape_{trade_id}.html', 'w', encoding='utf-8') as f:
            f.write(html)
        
        await browser.close()
        return {
            'trade_id': trade_id,
            'emails': emails,
            'phones': phones,
            'names': names,
            'has_contacts_block': contacts_idx >= 0
        }


async def main():
    import sys
    trade_ids = sys.argv[1:] if len(sys.argv) > 1 else ['11205', '11222']
    
    print(f"🚀 Advanced Contact Scraper\n")
    
    for trade_id in trade_ids:
        try:
            result = await scrape_with_clicks(trade_id)
        except Exception as e:
            print(f"❌ Ошибка для {trade_id}: {e}")
        print("\n" + "="*80 + "\n")


if __name__ == '__main__':
    asyncio.run(main())
