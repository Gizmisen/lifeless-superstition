#!/usr/bin/env python3
"""
Infer category names from procurement titles using simple heuristics.
- Fetches buys from API (first N pages)
- Groups titles by `ref_submissions_categories_id`
- Extracts frequent tokens per ID and suggests a human-readable name
- Saves `inferred_category_map.json` and applies mapping to existing `procurements_cache.json`
"""

import requests
import warnings
import re
import json
import collections
import logging

warnings.filterwarnings('ignore')
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

COOKIES = {
    'i18n_redirected': 'ru',
    '_ga': 'GA1.1.1512509498.1758280468',
    'auth': '%7B%22authenticated%22%3Atrue%7D'
}

STOPWORDS = {
    'и','в','на','с','по','для','из','от','по','срок','состав','работ','услуг','предоставление',
    'оказание','поставки','поставка','закупка','покупка','купить','продажа','№','комплект','шт',
    'услуги','товары','работы','и.т.д','т.д','за','окончание'
}

NONCYR = re.compile(r'[^а-яё0-9\-\s]', re.IGNORECASE)
TOKENSPLIT = re.compile(r"[\s\-]+")

SESSION = requests.Session()
SESSION.verify = False
SESSION.cookies.update(COOKIES)


def clean_tokens(text):
    text = text.lower()
    text = NONCYR.sub(' ', text)
    toks = [t.strip() for t in TOKENSPLIT.split(text) if t.strip()]
    toks = [t for t in toks if len(t) >= 3 and t not in STOPWORDS]
    return toks


def fetch_buys(pages=13, per_page=20):
    buys = []
    for page in range(1, pages+1):
        url = f'https://api.qpartners.kz/api/public/trade/buys?page={page}&per_page={per_page}'
        try:
            r = SESSION.get(url, timeout=10)
            if r.status_code != 200:
                logger.warning(f'Page {page} status {r.status_code}, skipping')
                continue
            data = r.json()
            buys.extend(data.get('data', []))
        except Exception as e:
            logger.warning(f'Error fetching page {page}: {e}')
    return buys


def build_mapping_from_titles(buys):
    groups = {}
    id_to_titles = collections.defaultdict(list)
    id_counts = collections.Counter()
    id_by_buyid = {}

    for b in buys:
        bid = b.get('id')
        cid = b.get('ref_submissions_categories_id')
        title = b.get('name') or b.get('title') or ''
        id_by_buyid[str(bid)] = cid
        if cid is None:
            continue
        id_counts[cid] += 1
        id_to_titles[cid].append(title)

    mapping = {}
    for cid, titles in id_to_titles.items():
        counter = collections.Counter()
        for t in titles:
            toks = clean_tokens(t)
            counter.update(toks)
        # Pick top tokens
        most_common = [tok for tok, _ in counter.most_common(5)]
        if not most_common:
            suggested = 'Прочее'
        else:
            # Try to form a readable phrase: first top token, maybe second
            # Capitalize first word; if numeric patterns found, keep them
            if len(most_common) >= 2 and most_common[0] != most_common[1]:
                suggested = f"{most_common[0].capitalize()} {most_common[1]}"
            else:
                suggested = most_common[0].capitalize()
        mapping[cid] = {
            'suggested_name': suggested,
            'top_tokens': most_common,
            'count': len(titles)
        }
    return mapping, id_by_buyid, id_counts


def apply_mapping_to_cache(mapping, id_by_buyid, cache_path='/workspaces/codespaces-flask/procurements_cache.json'):
    try:
        with open(cache_path, 'r') as f:
            cache = json.load(f)
    except Exception as e:
        logger.error(f'Cannot load cache: {e}')
        return False

    applied = 0
    for proc in cache:
        bid = str(proc.get('id'))
        api_cid = id_by_buyid.get(bid)
        if api_cid is not None and api_cid in mapping:
            new_cat = mapping[api_cid]['suggested_name']
            if proc.get('category') != new_cat:
                proc['category'] = new_cat
                applied += 1
    with open(cache_path, 'w') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    return applied


def main():
    logger.info('\n🔎 Сбор данных из API и инференс категорий (heuristics)')
    buys = fetch_buys(pages=13)
    logger.info(f'✔️ Загружено закупок: {len(buys)}')
    mapping, id_by_buyid, id_counts = build_mapping_from_titles(buys)

    # Сохраним мапу
    out_path = '/workspaces/codespaces-flask/inferred_category_map.json'
    with open(out_path, 'w') as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
    logger.info(f'💾 Сохранена mапа в {out_path} (IDs: {len(mapping)})')

    # Применим к кэшу
    applied = apply_mapping_to_cache(mapping, id_by_buyid)
    logger.info(f'🔁 Применено изменений в кэше: {applied}')

    # Выведем краткую статистику
    logger.info('\n📋 Итог по мапе (id: count -> suggested_name):')
    for cid, info in sorted(mapping.items(), key=lambda x: x[1]['count'], reverse=True):
        print(f"  {cid}: {info['count']} -> {info['suggested_name']} (top: {', '.join(info['top_tokens'][:3])})")

if __name__ == '__main__':
    main()
