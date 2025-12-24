# 🎯 Быстрый старт: Категории и группы

## Что восстановлено?

✅ **15 категорий** (Ремонт, Транспорт, Материалы и т.д.)
✅ **5 групп** (Работы и услуги, Технологические материалы и т.д.)
✅ **45 закупок** с корректными данными

## Как это использовать?

### 1️⃣ Получить все группы (для фильтра на сайте)
```bash
curl http://localhost:5001/api/groups
```

Ответ:
```json
{
  "success": true,
  "count": 5,
  "groups": [
    { "id": 1, "name": "Работы и услуги", "count": 14, "icon": "👷" },
    { "id": 2, "name": "Прочее", "count": 20, "icon": "📦" },
    ...
  ]
}
```

### 2️⃣ Получить все категории (для фильтра на сайте)
```bash
curl http://localhost:5001/api/categories
```

Ответ:
```json
{
  "success": true,
  "count": 15,
  "categories": [
    { "id": 1, "name": "Ремонт и обслуживание", "count": 6, "icon": "🔧" },
    { "id": 2, "name": "Прочее", "count": 20, "icon": "📦" },
    ...
  ]
}
```

### 3️⃣ Получить закупки с категориями
```bash
curl http://localhost:5001/api/procurements | python3 -m json.tool | head -100
```

Каждая закупка имеет:
- `id` - ID закупки
- `category` - категория (например, "Ремонт и обслуживание")
- `group` - группа (например, "Работы и услуги")
- `documents` - список документов
- `title`, `amount`, `dates`, и т.д.

## Интеграция на фронтенд

### HTML фильтр по группам
```html
<select id="groupFilter">
  <option value="">Все группы</option>
  <!-- Заполнить через JavaScript -->
</select>

<script>
fetch('/api/groups')
  .then(r => r.json())
  .then(data => {
    const select = document.getElementById('groupFilter');
    data.groups.forEach(g => {
      const opt = document.createElement('option');
      opt.value = g.name;
      opt.textContent = `${g.icon} ${g.name} (${g.count})`;
      select.appendChild(opt);
    });
  });
</script>
```

### HTML фильтр по категориям
```html
<select id="categoryFilter">
  <option value="">Все категории</option>
  <!-- Заполнить через JavaScript -->
</select>

<script>
fetch('/api/categories')
  .then(r => r.json())
  .then(data => {
    const select = document.getElementById('categoryFilter');
    data.categories.forEach(c => {
      const opt = document.createElement('option');
      opt.value = c.name;
      opt.textContent = `${c.icon} ${c.name} (${c.count})`;
      select.appendChild(opt);
    });
  });
</script>
```

## Структура данных закупки

```javascript
{
  "id": "11260",
  "number": "11260",
  "title": "Перевозка рисовой золы",
  "category": "Транспортные услуги",      // ← категория
  "group": "Работы и услуги",              // ← группа
  "amount": "1234567.89",
  "raw_amount": "1.234.567,89",
  "method": "Открытый тендер",
  "status": "active",
  "start_date": "15.12.2025 17:09",
  "end_date": "17.12.2025 11:30",
  "organizer": "ТОО Компания",
  "documents": [
    {
      "name": "Сертификат качества",
      "download_url": "https://...",
      "real_document": true,
      "source": "api"
    }
  ],
  "contacts": {
    "name": "Контактное лицо",
    "email": "email@company.kz",
    "phone": "+7 (XXX) XXX-XX-XX"
  },
  "link": "https://qpartners.kz/public/buys/show/11260"
}
```

## Фильтрация на фронтенде

### Пример 1: Показать только "Работы и услуги"
```javascript
const groupName = "Работы и услуги";
fetch('/api/procurements')
  .then(r => r.json())
  .then(procs => {
    const filtered = procs.filter(p => p.group === groupName);
    console.log(`Найдено ${filtered.length} закупок в группе "${groupName}"`);
    // Отобразить на странице
  });
```

### Пример 2: Показать только "Ремонт и обслуживание"
```javascript
const categoryName = "Ремонт и обслуживание";
fetch('/api/procurements')
  .then(r => r.json())
  .then(procs => {
    const filtered = procs.filter(p => p.category === categoryName);
    console.log(`Найдено ${filtered.length} закупок в категории "${categoryName}"`);
    // Отобразить на странице
  });
```

### Пример 3: Комбинированный фильтр
```javascript
const selectedGroup = "Работы и услуги";
const selectedCategory = "Ремонт и обслуживание";

fetch('/api/procurements')
  .then(r => r.json())
  .then(procs => {
    const filtered = procs.filter(p => 
      p.group === selectedGroup && 
      p.category === selectedCategory
    );
    console.log(`Найдено ${filtered.length} закупок`);
  });
```

## ⚡ Обновление данных

Если вы добавили новые закупки, обновите кэш:

```bash
# Через браузер - откройте
http://localhost:5001/refresh?fast=false&pages=5

# Или через Python
python3 << 'EOF'
from app import fetch_procurements_from_api, save_cache
procurements = fetch_procurements_from_api(fast_mode=False, max_pages=5)
# Кэш автоматически сохранится
EOF
```

## 📊 Статистика

| Метрика | Значение |
|---------|----------|
| **Всего закупок** | 45 |
| **Категорий** | 15 |
| **Групп** | 5 |
| **Документов** | 62+ |
| **Последний парсинг** | 2025-12-17 05:17:40 |
| **Время парсинга** | 124.4 сек (3 страницы) |

## 🐛 Проблемы?

Если категории/группы не отображаются:

1. **Проверить кэш файл**:
   ```bash
   ls -lah procurements_cache.json
   ```

2. **Проверить API**:
   ```bash
   curl http://localhost:5001/api/categories
   ```

3. **Перепарсить данные**:
   ```bash
   # Удалить старый кэш
   rm procurements_cache.json
   
   # Запустить парсинг
   curl http://localhost:5001/refresh?pages=3
   ```

4. **Проверить логи**:
   ```bash
   tail -100 /path/to/flask.log
   ```

---

**Готово!** Категории и группы работают и доступны через API. 🚀

