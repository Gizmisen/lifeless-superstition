#!/usr/bin/env python3
"""
АГРЕССИВНЫЙ парсер контактов: ВСЕ способы получить контакты.
Включает: HTML парсинг, data-атрибуты, JSON в скриптах, XHR анализ, hidden элементы.
"""
import requests
import json
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin, unquote
import sys
import time
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://qpartners.kz"
API_BASE_URL = "https://api.qpartners.kz"

# Используем те же cookies что и в приложении
COOKIES = {
    "_ga": "GA1.1.1512509498.1758280468",
    "_ga_WCLLT03GTJ": "GS2.1.s1765532427$o101$g1$t1765532431$j56$l0$h0",
    "auth": "%7B%22authenticated%22%3Atrue%2C%22profile%22%3A%7B%22id%22%3A4723%2C%22first_name%22%3A%224322%22%2C%22middle_name%22%3A%2232212%22%2C%22last_name%22%3A%2232112%22%2C%22identifier%22%3A%22%22%2C%22email%22%3A%22hegime8804%40roastic.com%22%2C%22phone%22%3A%2297183802211%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22permissions%22%3A%5B%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22roles%22%3A%5B%7B%22id%22%3A3%2C%22code%22%3A%22admin%22%2C%22name%22%3A%22%D0%90%D0%B4%D0%BC%D0%B8%D0%BD%D0%B8%D1%81%D1%82%D1%80%D0%B0%D1%82%D0%BE%D1%80%20%D0%BA%D0%BE%D0%BC%D0%BF%D0%B0%D0%BD%D0%B8%D0%B8%22%7D%2C%7B%22id%22%3A4%2C%22code%22%3A%22employee%22%2C%22name%22%3A%22%D0%A1%D0%BE%D1%82%D1%80%D1%83%D0%B4%D0%BD%D0%B8%D0%BA%22%7D%2C%7B%22id%22%3A5%2C%22code%22%3A%22supplier%22%2C%22name%22%3A%22%D0%9F%D0%BE%D1%81%D1%82%D0%B0%D0%B2%D1%89%D0%B8%D0%BA%22%7D%5D%7D%5D%2C%22roles%22%3A%5B%7B%22id%22%3A1%2C%22code%22%3A%22user%22%2C%22name%22%3A%22%D0%9F%D0%BE%D0%BB%D1%8C%D0%B7%D0%BE%D0%B2%D0%B0%D1%82%D0%B5%D0%BB%D1%8C%22%7D%5D%2C%22links%22%3A%5B%5D%2C%22userCompany%22%3A%7B%22id%22%3A4794%2C%22sys_companies_units_id%22%3Anull%2C%22sys_companies_id%22%3A3950%2C%22sys_users_id%22%3A4723%2C%22position%22%3Anull%2C%22created_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22updated_at%22%3A%222025-12-10T04%3A08%3A02.000000Z%22%2C%22deleted_at%22%3Anull%2C%22is_active%22%3A1%7D%7D%2C%22company%22%3A%7B%22id%22%3A3950%2C%22name%22%3A%22Ameriabank%20CJSC%22%2C%22identifier%22%3A%22841140012390%22%2C%22country%22%3A%22%D0%91%D0%A0%D0%A3%D0%9D%D0%95%D0%99-%D0%94%D0%90%D0%A0%D0%A3%D0%A1%D0%A1%D0%90%D0%9B%D0%90%D0%9C%22%2C%22created_at%22%3A%2210.12.2025%22%2C%22is_customer%22%3Afalse%2C%22is_supplier%22%3Atrue%7D%2C%22token%22%3A%22244601%7CdGzJ5BRHSQt1YwRhrgBFmuijPjFOaCQFvZK31Ddi%22%7D",
    "i18n_redirected": "ru",
    "token": "244601%7CdGzJ5BRHSQt1YwRhrgBFmuijPjFOaCQFvZK31Ddi"
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',
    'Referer': 'https://qpartners.kz/public/buys',
    'Origin': 'https://qpartners.kz',
    'Connection': 'keep-alive',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Cache-Control': 'max-age=0',
}

def extract_contacts_aggressive(trade_id):
    """Экстремально агрессивный парсинг контактов"""
    print(f"\n{'='*80}")
    print(f"АГРЕССИВНЫЙ ПАРСИНГ КОНТАКТОВ: {trade_id}")
    print(f"{'='*80}")
    
    session = requests.Session()
    session.cookies.update(COOKIES)
    session.headers.update(HEADERS)
    session.verify = False
    
    page_url = f"{BASE_URL}/public/buys/show/{trade_id}"
    
    try:
        # === 1. СКАЧИВАЕМ СТРАНИЦУ ===
        print(f"\n📥 Скачиваем: {page_url}")
        resp = session.get(page_url, timeout=20)
        print(f"Status: {resp.status_code}, Length: {len(resp.text)} bytes")
        
        if resp.status_code != 200:
            print(f"❌ Ошибка: статус {resp.status_code}")
            return None
        
        html = resp.text
        soup = BeautifulSoup(html, 'html.parser')
        
        # === 2. ПОИСК КОНТАКТНОЙ ИНФОРМАЦИИ ===
        results = {
            'emails': [],
            'phones': [],
            'names': [],
            'locations': [],
            'raw_contacts_blocks': []
        }
        
        # 2A. Явные ссылки mailto: и tel:
        print("\n🔍 [1] Ищу mailto: и tel: ссылки...")
        for a in soup.find_all('a'):
            href = a.get('href', '')
            text = a.get_text(strip=True)
            if href.startswith('mailto:'):
                email = href.replace('mailto:', '').strip()
                if email:
                    results['emails'].append(email)
                    print(f"   📧 {email}")
            elif href.startswith('tel:'):
                phone = href.replace('tel:', '').strip()
                if phone:
                    results['phones'].append(phone)
                    print(f"   ☎️ {phone}")
        
        # 2B. Regex поиск в видимом тексте
        print("\n🔍 [2] Regex в видимом тексте...")
        all_text = soup.get_text(separator='\n', strip=True)
        
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', all_text)
        for e in emails:
            if e not in results['emails'] and 'qpartners' not in e.lower():
                results['emails'].append(e)
                print(f"   📧 {e}")
        
        phones = re.findall(r'\+?7\s?[\(\-]?\d{3}[\)\-]?\s?\d{3}[\-]?\d{2}[\-]?\d{2}|\+?\d{1,3}[\s\-\(]?\d{2,4}[\s\-\)]?\d{2,4}[\s\-]?\d{2,4}', all_text)
        for p in phones:
            clean_p = re.sub(r'[\s\(\)\-]', '', p)
            if len(clean_p) >= 10 and p not in results['phones']:
                results['phones'].append(p)
                print(f"   ☎️ {p}")
        
        # 2C. Поиск в data-атрибутах
        print("\n🔍 [3] Data-атрибуты и hidden элементы...")
        for elem in soup.find_all(attrs=True):
            for attr_name in elem.attrs:
                if 'contact' in attr_name.lower() or 'email' in attr_name.lower() or 'phone' in attr_name.lower():
                    attr_val = elem.attrs.get(attr_name, '')
                    if isinstance(attr_val, (str, list)):
                        if isinstance(attr_val, list):
                            attr_val = ' '.join(attr_val)
                        if attr_val and len(attr_val) < 500:
                            print(f"   📌 {attr_name}: {attr_val[:100]}")
                            results['raw_contacts_blocks'].append(attr_val)
        
        # 2D. Поиск в скрытых div'ах и классах
        print("\n🔍 [4] Скрытые div'ы (display:none, hidden, etc)...")
        for elem in soup.find_all(['div', 'p', 'span']):
            style = elem.get('style', '').lower()
            classes = elem.get('class', [])
            if any(x in style for x in ['display:none', 'hidden', 'visibility:hidden']) or any('hidden' in c for c in classes):
                text = elem.get_text(strip=True)[:200]
                if text and any(c in text for c in ['@', '+7', 'контакт', 'email', 'phone']):
                    print(f"   👻 {text}")
                    results['raw_contacts_blocks'].append(text)
        
        # 2E. Парсинг JSON embedded в HTML (JSON-LD, window.__data__, etc)
        print("\n🔍 [5] JSON в скриптах (embedded data)...")
        for script in soup.find_all('script'):
            script_text = script.string or ''
            if not script_text or script.get('type') == 'application/ld+json':
                continue
            
            # Ищем JSON массивы и объекты
            json_matches = re.findall(r'\{[^{}]*(?:"(?:email|phone|contact|contactPhone|contactEmail)"[^}]*)\}', script_text, re.IGNORECASE | re.DOTALL)
            for match in json_matches[:5]:  # Ограничиваем
                print(f"   JSON: {match[:100]}...")
                results['raw_contacts_blocks'].append(match)
                try:
                    obj = json.loads(match)
                    for k, v in obj.items():
                        if isinstance(v, str) and ('@' in v or '+7' in v or len(v) > 5):
                            print(f"      → {k}: {v}")
                            if '@' in v:
                                results['emails'].append(v)
                            elif '+7' in v or v[0].isdigit():
                                results['phones'].append(v)
                except:
                    pass
        
        # 2F. Посмотрим весь window.__data__ если есть
        window_data = re.search(r'window\.__data__\s*=\s*(\{.*?\});', html, re.DOTALL)
        if window_data:
            print("\n🔍 [6] window.__data__ найден!")
            try:
                data_str = window_data.group(1)
                # Пытаемся спарсить
                data_obj = json.loads(data_str[:5000])  # Ограничиваем размер
                print(f"   window.__data__ keys: {list(data_obj.keys())[:10]}")
                # Рекурсивный поиск email/phone
                def find_contacts_in_obj(obj, depth=0):
                    if depth > 5:
                        return
                    if isinstance(obj, dict):
                        for k, v in list(obj.items())[:20]:
                            if isinstance(v, str):
                                if '@' in v and '.' in v:
                                    print(f"      📧 [{k}]: {v}")
                                    results['emails'].append(v)
                                elif '+7' in v or (v.startswith('7') and len(v) > 10):
                                    print(f"      ☎️ [{k}]: {v}")
                                    results['phones'].append(v)
                            elif isinstance(v, (dict, list)):
                                find_contacts_in_obj(v, depth + 1)
                    elif isinstance(obj, list):
                        for it in obj[:10]:
                            find_contacts_in_obj(it, depth + 1)
                
                find_contacts_in_obj(data_obj)
            except Exception as e:
                print(f"   ⚠️ Не смог спарсить window.__data__: {e}")
        
        # 2G. API запрос дополнительно
        print("\n🔍 [7] API fallback...")
        api_urls = [
            f"{API_BASE_URL}/api/public/trade/buys/{trade_id}",
            f"{API_BASE_URL}/api/trade/buys/{trade_id}",
            f"{API_BASE_URL}/api/public/trade/buys/{trade_id}/contacts",
        ]
        for api_url in api_urls:
            try:
                r = session.get(api_url, timeout=10)
                if r.status_code == 200:
                    data = r.json()
                    payload = data.get('data', data) if isinstance(data, dict) else data
                    
                    # Рекурсивно ищем контакты в JSON
                    def extract_from_api(obj):
                        if isinstance(obj, dict):
                            for k, v in obj.items():
                                if isinstance(v, str):
                                    if '@' in v and '.' in v and len(v) < 100:
                                        if v not in results['emails']:
                                            results['emails'].append(v)
                                            print(f"   API 📧 {v}")
                                    elif ('+7' in v or (k.lower() in ['phone', 'contactphone'] and v)) and len(v) < 50:
                                        if v not in results['phones']:
                                            results['phones'].append(v)
                                            print(f"   API ☎️ {v}")
                                elif isinstance(v, (dict, list)):
                                    extract_from_api(v)
                        elif isinstance(obj, list):
                            for it in obj:
                                extract_from_api(it)
                    
                    extract_from_api(payload)
            except Exception as e:
                pass  # Тихо
        
        # === 3. ИТОГИ ===
        print(f"\n{'='*80}")
        print("📊 ИТОГИ ПАРСИНГА:")
        print(f"{'='*80}")
        print(f"✉️  Email'ы ({len(set(results['emails']))}):")
        for e in set(results['emails']):
            if 'qpartners' not in e.lower() and 'support' not in e.lower():
                print(f"   • {e}")
        
        print(f"\n☎️  Телефоны ({len(set(results['phones']))}):")
        for p in set(results['phones']):
            print(f"   • {p}")
        
        # Сохраняем в файл для дальнейшего анализа
        output_file = f"/tmp/contacts_{trade_id}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'trade_id': trade_id,
                'emails': list(set(results['emails'])),
                'phones': list(set(results['phones'])),
                'html_length': len(html),
                'page_url': page_url
            }, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Сохранено в {output_file}")
        
        return results
        
    except Exception as e:
        print(f"❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == '__main__':
    # Берём ID из аргументов или используем тестовые
    trade_ids = sys.argv[1:] if len(sys.argv) > 1 else ['11222', '11215', '11213']
    
    for tid in trade_ids:
        extract_contacts_aggressive(tid)
        time.sleep(0.5)
