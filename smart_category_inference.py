#!/usr/bin/env python3
"""
Advanced category inference for procurements without explicit category.
Uses name similarity + keyword matching to assign categories.
"""

import json
import re
from collections import Counter
import difflib

# Load existing cache
with open('/workspaces/codespaces-flask/procurements_cache.json', 'r') as f:
    cache = json.load(f)

# Load inferred category map
with open('/workspaces/codespaces-flask/inferred_category_map.json', 'r') as f:
    cat_map = json.load(f)

# Build category keywords database from known examples
# We'll extract keywords from procurements that ALREADY have categories from the map
cat_keywords = {}
for cid_str, info in cat_map.items():
    cat_name = info.get('final_name', 'Прочее')
    if cat_name not in cat_keywords:
        cat_keywords[cat_name] = set()
    # Add top tokens as keywords
    for token in info.get('top_tokens', []):
        if token and len(token) >= 3:
            cat_keywords[cat_name].add(token.lower())

print("📚 Ключевые слова по категориям:")
for cat, kw in sorted(cat_keywords.items()):
    print(f"  {cat}: {list(kw)[:5]}")

# Now infer categories for procurements that are currently "Прочее"
def infer_category(title, description=""):
    """Infer category from title using keyword matching and similarity."""
    if not title:
        return "Прочее"
    
    desc = description if description else ""
    text = (str(title) + " " + str(desc)).lower()
    
    # Method 1: Direct keyword matching
    scores = {}
    for cat, keywords in cat_keywords.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scores[cat] = score
    
    if scores:
        best_cat = max(scores.items(), key=lambda x: x[1])[0]
        return best_cat
    
    # Method 2: Pattern matching (fallback)
    patterns = {
        'Ремонт и обслуживание': r'ремонт|обслуж|техническ|ремонта',
        'Сварочные материалы': r'свар|электрод|проволок',
        'Запчасти и расходные материалы': r'запчаст|расходн|деталь|узел',
        'Услуги персонала': r'персонал|рабочи|специалист|услуг',
        'Оборудование': r'оборудован|аппарат|машина|станок',
        'Видеонаблюдение': r'видео|камера|наблюдени|мониторинг',
        'Транспортные услуги': r'транспорт|доставк|перевоз|логистик',
        'Монтаж и пусконаладка': r'монтаж|установ|пусконалад|сборк',
        'Строительные материалы': r'строи|кирпич|доска|бетон',
        'Электрооборудование': r'электр|провод|кабель|трансформ',
    }
    
    for cat, pattern in patterns.items():
        if re.search(pattern, text):
            return cat
    
    return "Прочее"

# Apply inference to all procurements
inference_count = 0
inferred = Counter()
for proc in cache:
    if proc.get('category') == 'Прочее':
        old_cat = proc['category']
        new_cat = infer_category(proc.get('title', ''), proc.get('description', ''))
        if new_cat != old_cat:
            proc['category'] = new_cat
            inference_count += 1
            inferred[new_cat] += 1

print(f"\n✅ Инферировано категорий: {inference_count}")
print("\n📊 Распределение инферированных:")
for cat, count in inferred.most_common():
    print(f"  {cat}: +{count}")

# Save updated cache
with open('/workspaces/codespaces-flask/procurements_cache.json', 'w') as f:
    json.dump(cache, f, ensure_ascii=False, indent=2)

print("\n💾 Кэш обновлён")

# Show final stats
final_stats = Counter(p.get('category', 'Прочее') for p in cache)
print(f"\n📈 ФИНАЛЬНОЕ РАСПРЕДЕЛЕНИЕ ({len(cache)} закупок):")
for cat, count in final_stats.most_common(25):
    pct = 100 * count / len(cache)
    print(f"  {cat}: {count} ({pct:.1f}%)")
