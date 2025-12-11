"""
Category normalization utility.
Applies heuristic rules to normalize raw category names to standardized labels.
"""

import re
try:
    import pymorphy2
    MORPH = pymorphy2.MorphAnalyzer()
except Exception:
    MORPH = None

NORMALIZATION_RULES = [
    (r'ремонт|обслуж', 'Ремонт и обслуживание'),
    (r'видеонаблюд', 'Видеонаблюдение'),
    (r'радиостанц|радио|связ', 'Связь / Радиосвязь'),
    (r'монтаж|установ|пусконалад', 'Монтаж и пусконаладка'),
    (r'труб', 'Трубопроводы и фитинги'),
    (r'проволок|свар', 'Сварочные материалы'),
    (r'электрод', 'Электроды и расходники'),
    (r'аудит', 'Технический аудит'),
    (r'техническ', 'Техническое обслуживание'),
    (r'транспорт|перевоз', 'Транспортные услуги'),
    (r'аренд', 'Аренда оборудования'),
    (r'оргтехник', 'Оргтехника'),
    (r'оборудован', 'Оборудование'),
    (r'машин|станок|станки', 'Машины и оборудование'),
    (r'скребок|ножниц', 'Запчасти и расходные материалы'),
    # Дополнительные правила для инферированных имён
    (r'верх|кольцо|5832', 'Запчасти и расходные материалы'),
    (r'персонала|воздуха|шахты', 'Услуги персонала'),
    (r'разработка|горизонта|проектирование', 'Проектные работы'),
    (r'цсп|круэ|110', 'Электрооборудование'),
    (r'оркен|санитарно|эпидемиологическое', 'Санитарно-техническое обслуживание'),
    (r'цоеи|проведение|223', 'Техническое обслуживание'),
    (r'густая|смазка', 'Смазочные материалы'),
    (r'фурмы|аварийные', 'Запчасти и расходные материалы'),
    (r'деревянных|конструкции', 'Строительные материалы'),
]


def normalize_category(raw_category: str) -> str:
    """
    Normalize raw category name using heuristic rules.
    
    Args:
        raw_category: Original category name (e.g., from API or HTML)
    
    Returns:
        Normalized category name
    """
    if not raw_category or raw_category.strip() == '':
        return 'Прочее'
    
    text = raw_category.lower()
    # if pymorphy2 is available, lemmatize tokens to improve matching
    if MORPH:
        toks = re.findall(r"[\w\-]+", text)
        lemmas = []
        for t in toks:
            try:
                p = MORPH.parse(t)[0]
                lemmas.append(p.normal_form)
            except Exception:
                lemmas.append(t)
        text = ' '.join(lemmas)
    
    # Apply rules in order
    for pattern, label in NORMALIZATION_RULES:
        if re.search(pattern, text):
            return label
    
    # Fallback: return original (capitalized first word)
    words = raw_category.strip().split()
    if words:
        return words[0].capitalize() + (' ' + ' '.join(words[1:]) if len(words) > 1 else '')
    
    return 'Прочее'
