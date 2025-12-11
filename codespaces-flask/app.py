from flask import Flask, render_template, jsonify, send_file, request
import os
import json
import requests
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
import time
import re
import io
import zipfile
from urllib.parse import unquote

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key'

DATA_FILE = 'procurements_cache.json'
API_URL = "https://api.qpartners.kz/api/public/trade/buys"
DETAIL_URL = "https://api.qpartners.kz/api/public/trade/buy/"
SITE_URL = "https://qpartners.kz/public/trade/buy/"

def save_cache(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_cache():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def fetch_documents_from_page(trade_id):
    url = f"{SITE_URL}{trade_id}"
    documents = []
    try:
        html = requests.get(url, timeout=15).text
        soup = BeautifulSoup(html, 'html.parser')

        for a in soup.find_all('a', href=True):
            href = a['href']
            if any(ext in href.lower() for ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx']):
                doc_url = href if href.startswith('http') else f"https://qpartners.kz{href}"
                name = a.text.strip() or os.path.basename(href)
                documents.append({
                    "name": name,
                    "url": doc_url,
                    "type": os.path.splitext(doc_url)[1].replace('.', '').upper()
                })
    except Exception as e:
        print(f"⚠️ Ошибка парсинга документов для {trade_id}: {e}")
    return documents

def fetch_trade_details(trade_id):
    try:
        resp = requests.get(f"{DETAIL_URL}{trade_id}", timeout=15)
        if resp.status_code == 200:
            data = resp.json().get('data', {})
            data['documents'] = fetch_documents_from_page(trade_id)
            return data
    except Exception as e:
        print(f"⚠️ Ошибка получения деталей: {e}")
    return {}

def fetch_all_procurements():
    print("🔄 Загрузка закупок с API QPartners...")
    all_data = []
    page = 1
    per_page = 15

    while True:
        try:
            params = {"page": page, "per_page": per_page}
            resp = requests.get(API_URL, params=params, timeout=15)
            if resp.status_code != 200:
                break

            data = resp.json().get('data', [])
            if not data:
                break

            print(f"📦 Страница {page}: {len(data)} записей")
            for item in data:
                trade_id = item.get('id')
                details = fetch_trade_details(trade_id)

                all_data.append({
                    "id": trade_id,
                    "number": item.get("number", ""),
                    "title": item.get("name", ""),
                    "amount": item.get("amount", ""),
                    "method": item.get("method", {}).get("name", "") if isinstance(item.get("method"), dict) else "",
                    "start_date": item.get("start_date", ""),
                    "end_date": item.get("end_date", ""),
                    "status": item.get("status", {}).get("name", "") if isinstance(item.get("status"), dict) else "",
                    "link": f"{SITE_URL}{trade_id}",
                    "organizer": details.get('organizer', {}).get('name', '') if details else "",
                    "category": details.get('category', {}).get('name', '') if details else "",
                    "description": details.get('description', ''),
                    "documents": details.get('documents', [])
                })
            if len(data) < per_page:
                break
            page += 1
            time.sleep(1)
        except Exception as e:
            print(f"❌ Ошибка на странице {page}: {e}")
            break

    print(f"✅ Собрано закупок: {len(all_data)}")
    return all_data

def safe_filename(filename):
    return re.sub(r'[<>:"/\\|?*]', '_', filename)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/procurements')
def api_procurements():
    data = load_cache()
    return jsonify({"success": True, "count": len(data), "procurements": data})

@app.route('/refresh')
def refresh():
    data = fetch_all_procurements()
    if data:
        save_cache(data)
        return jsonify({"success": True, "message": f"Обновлено {len(data)} закупок"})
    return jsonify({"success": False, "error": "Ошибка обновления"})

@app.route('/download-all')
def download_all():
    data = load_cache()
    if not data:
        return jsonify({"success": False, "error": "Нет данных"})

    expanded = []
    docs = []

    for p in data:
        expanded.append({
            "Номер": p.get("number"),
            "Название": p.get("title"),
            "Сумма": p.get("amount"),
            "Метод": p.get("method"),
            "Начало": p.get("start_date"),
            "Окончание": p.get("end_date"),
            "Статус": p.get("status"),
            "Организатор": p.get("organizer"),
            "Категория": p.get("category"),
            "Описание": p.get("description"),
            "Ссылка": p.get("link"),
            "Количество документов": len(p.get("documents", []))
        })
        for d in p.get("documents", []):
            docs.append({
                "Номер": p.get("number"),
                "Название": p.get("title"),
                "Документ": d.get("name"),
                "Тип": d.get("type"),
                "Ссылка": d.get("url")
            })

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        pd.DataFrame(expanded).to_excel(writer, sheet_name="Закупки", index=False)
        pd.DataFrame(docs).to_excel(writer, sheet_name="Документы", index=False)
    output.seek(0)

    filename = f"закупки_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(output, as_attachment=True, download_name=filename,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/download-documents/<trade_id>')
def download_documents(trade_id):
    data = load_cache()
    p = next((x for x in data if str(x.get("id")) == str(trade_id)), None)
    if not p:
        return jsonify({"success": False, "error": "Не найдено"})

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
        for doc in p.get("documents", []):
            try:
                r = requests.get(doc['url'], timeout=20)
                if r.status_code == 200:
                    zipf.writestr(safe_filename(doc['name']), r.content)
            except Exception as e:
                print(f"⚠️ {e}")

    zip_buffer.seek(0)
    return send_file(zip_buffer, as_attachment=True,
                     download_name=f"документы_{p.get('number', trade_id)}.zip",
                     mimetype="application/zip")

@app.route('/download-document')
def download_single():
    url = request.args.get('url')
    name = request.args.get('name', 'document.pdf')
    if not url:
        return jsonify({"success": False, "error": "Нет URL"})
    try:
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            return send_file(io.BytesIO(r.content), as_attachment=True,
                             download_name=safe_filename(name))
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

if __name__ == '__main__':
    if not os.path.exists(DATA_FILE):
        print("📦 Создаем начальный кэш...")
        data = fetch_all_procurements()
        save_cache(data)
    app.run(debug=True, port=5000)