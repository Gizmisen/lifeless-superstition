# QPartners Procurement Parser - AI Agent Instructions

## 🎯 Project Overview

**QPartners Parser** is a Flask-based web scraper that aggregates government procurement data from `qpartners.kz` (Kazakhstan's procurement platform). It serves as both a backend API and web interface for browsing, filtering, and exporting procurement records.

### Architecture
- **Backend**: Flask app (`app.py`) - parses API, handles authentication, manages cache
- **Frontend**: Bootstrap 5 SPA in `templates/index.html` - interactive data browser
- **Data Layer**: JSON cache (`procurements_cache.json`) for persistence
- **External API**: https://api.qpartners.kz - source of procurement data

## 🔑 Critical Patterns & Workflows

### 1. **Authentication Flow**
The app uses cookie-based auth hardcoded in `app.py` (lines 45-56):
```python
COOKIES = {
    'i18n_redirected': 'ru',
    '_ga': 'GA1.1.1512509498.1758280468',
    'auth': '%7B%22authenticated%22%3A...'  # URL-encoded session token
}
```
**Key constraint**: Cookies are time-limited and must be manually refreshed. When requests fail with 401/403, first check if cookies have expired (test via `/debug-auth` endpoint).

### 2. **Data Fetching Strategy**
Three-tier approach (see `fetch_procurements_from_api()` ~line 120):

1. **Primary**: Query `/api/public/trade/buys` (paginated) → gets procurement list
2. **Secondary**: For each procurement, call `/api/public/trade/buys/{ID}/files` → gets documents with signed URLs
3. **Fallback**: Parse public HTML page as backup (rarely needed)

**Rate limiting**: `time.sleep(0.5)` between requests is REQUIRED - omitting causes 429 errors. Maintain this delay in any new batch operations.

### 3. **Document Handling**
Documents are fetched in two ways:

- **API documents** (preferred): Returned from `/api/public/trade/buys/{ID}/files` with pre-signed download URLs
- **Public page documents** (fallback): Parsed from HTML via BeautifulSoup (see `fetch_documents_from_public_page()`)

The frontend shows doc icons based on file extension (see `get_file_icon()` function). Always preserve the `source` field to track origin.

### 4. **Category & Group System**
Categories are dynamically loaded from the API:
- **API endpoint**: `/api/categories` returns list from `fetch_categories_from_api()` (~line 100)
- **Assignment**: During fetch, category is determined from:
  1. Item's `category` field from API response
  2. Full details from procurement page
  3. Default to "Прочее" (Miscellaneous)
- **Frontend**: JavaScript in `loadCategories()` populates filter buttons dynamically
- **Storage**: Each procurement record stores `category` field for filtering/export

When modifying category logic, update both the backend (`fetch_procurements_from_api()` ~line 280) and ensure the JS delegation event handler in `setupEventListeners()` still works.
Each procurement record has this structure:
```python
{
    'id': str,              # Trade ID (e.g., '10401')
    'title': str,           # Procurement name
    'amount': str,          # Formatted amount (e.g., '1,234,567 KZT')
    'raw_amount': float,    # Numeric for sorting
    'start_date': str,      # 'DD.MM.YYYY HH:MM' format
    'end_date': str,        # 'DD.MM.YYYY HH:MM' format
    'status': str,          # e.g., 'Опубликовано'
    'method': str,          # e.g., 'Открытый торг'
    'organizer': str,       # Company name
    'link': str,            # Public URL
    'documents': [...]      # See doc structure below
}
```

Document structure:
```python
{
    'id': str,
    'name': str,            # Filename
    'url': str,             # Download URL (may have signature)
    'type': str,            # File extension
    'size': str,            # File size (if available)
    'source': str,          # 'api_files' or 'public_page'
    'real_document': bool   # True if verified
}
```

### 5. **Date Parsing Complexity**
The `parse_and_format_date()` function (line 354) handles multiple incoming formats:
- `YYYY-MM-DD HH:MM:SS` (API standard)
- `DD.MM.YYYY HH:MM` (Russian format)
- `12 января 2025` (Russian text format)

**Always output format**: `DD.MM.YYYY HH:MM`

When adding date fields, pass through `parse_and_format_date()` - don't assume input format.

### 6. **Caching Strategy**
- Cache file: `procurements_cache.json`
- Load on startup (line 1997-2005)
- Update on `/refresh` endpoint (triggers `fetch_procurements_from_api()`)
- **Cache is persistent** - deletions require manual file removal

**Important**: Large cache (>1000 records) takes time to load - consider lazy pagination in frontend.

## 🚀 Developer Workflows

### Running Locally
```bash
# Install deps
pip install -r requirements.txt

# Run with auto-reload (dev mode)
python app.py

# Server at: http://localhost:5001
# Auth check: http://localhost:5001/debug-auth
# Admin endpoints: http://localhost:5001/admin-stats
```

### Testing New API Endpoints
1. Update `COOKIES` if expired (visit qpartners.kz, capture `auth` cookie)
2. Test via `/debug-*` routes first (don't modify production data)
3. Add `time.sleep(0.5)` between requests in loops
4. Log at INFO level: `logger.info(f"Description: {data}")`

### Key Debug Routes
- `/debug-auth` - Test authentication status
- `/api/procurements` - Get cached data as JSON
- `/test-real-documents/{ID}` - Fetch specific procurement details
- `/admin-stats` - Cache statistics
- `/api/categories` - Get available categories
- `/api/groups` - Get available groups (if configured)

## ⚠️ Common Gotchas

1. **SSL Verification Disabled**: `session.verify = False` at line 36 - this is intentional for self-signed cert handling
2. **Cookie Expiration**: Auth fails silently (200 status but no data) - always test `/debug-auth` first
3. **Document URLs**: May contain URL-encoded characters - use `unquote()` when processing
4. **Pagination**: API uses `per_page=20` by default - when fetching all, increment page number
5. **Timestamps**: Always use parsed timestamps for sorting, not raw strings

## 📦 Dependencies

Key packages (from `requirements.txt`):
- **Flask** (3.0.3) - Web framework, routes
- **requests** (2.32.3) - HTTP client for API calls
- **BeautifulSoup4** (4.12.3) - HTML parsing (fallback documents)
- **pandas** (2.2.3) - Data analysis (exported Excel/CSV)
- **APScheduler** (3.10.4) - Background tasks (imported but minimal usage)

**No ORM** - all data is JSON-based, not database-backed.

## 🛠️ When Modifying Code

- **Frontend changes**: Edit `templates/index.html` - uses inline Bootstrap 5 + vanilla JS
- **API changes**: Add routes before `if __name__ == '__main__'` block (line ~1990)
- **Parser changes**: Modify `fetch_*` functions, verify with test data first
- **New dependencies**: Add to `requirements.txt` AND document usage reason
- **Config changes**: Use environment variables (e.g., `PORT`, `DEBUG`)

Always maintain the cache structure when adding new fields - test with `load_cache()` to ensure backwards compatibility.
