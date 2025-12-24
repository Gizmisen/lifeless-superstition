# QPartners Procurement Parser — AI Guide

## Architecture Overview
**Single Flask app** (`app.py`, 2245 lines) managing procurement data from `https://api.qpartners.kz`. Two modes: **live API fetching** (full details, documents, contacts, lots) and **fast-mode** (skip heavy operations).

**Data flow:**
- `fetch_procurements_from_api()` → paginated `/api/public/trade/buys` API calls → per-procurement: documents, full details, lots, contacts → cached as JSON (`procurements_cache.json`)
- Frontend loads cache → users can filter by category, download docs as ZIP, export CSV

## Critical Domain Concepts
1. **Procurement record** (`dict`): `id|number|title|amount|raw_amount|method|status|start_date|end_date|category|link|organizer|description|full_details|documents|raw_amount`. Each has live-fetched `full_details{}` (detailed info from HTML parse) + `documents[]` list.
2. **Documents**: fetched from `/api/public/trade/buys/{id}/files` (primary), fallback to public page HTML parsing. Must set `real_document=True` + `source` field.
3. **Lots** (line items): from `/api/public/trade/buys/{id}/lots` or `/api/public/trade/buys/{id}` JSON, fallback HTML table parse. Contains `ozu_code|tnved_code|quantity|price|amount`.
4. **Dates**: multi-format parser (`parse_and_format_date`). Input: ISO, `DD.MM.YYYY`, Russian text (e.g., "12 января 2025"). Output: **strict `DD.MM.YYYY` or `DD.MM.YYYY HH:MM` string**, never `None`.
5. **Categories**: raw text normalized via regex rules in `category_normalizer.py` (e.g., "ремонт" → "Ремонт и обслуживание"). Admin UI at `/admin/categories` maps category IDs to canonical names.

## Authentication & Network
- **Cookies**: `Config.load_cookies()` reads from env (`AUTH_COOKIE`, `GA_COOKIE`) or `credentials.json`. Stored + merged in `RUNTIME_COOKIES` (runtime update endpoint: `POST /api/admin/cookies`).
- **Session**: SSL verify disabled (`session.verify=False`). Headers include User-Agent + Referer.
- **Rate limiting**: **MANDATORY `time.sleep(0.5)` between API calls** (loop line ~630); `0.1` only in fast-mode. Missing delays = 429 errors.
- **Auth check**: `GET /debug-auth` tests credentials; if 401/403 → cookies expired.

## Key Data Fetching Functions (understand before editing)
- `fetch_procurements_from_api(fast_mode=False, max_pages=None)`: main loop. Sets global `parsing_status` dict for UI progress. Returns list of procurement dicts.
- `fetch_documents_for_procurement_authenticated(trade_id)`: tries `/api/public/trade/buys/{id}/files` first, fallback to public page HTML parse. **Each doc must have `real_document=True` + `source` field**.
- `fetch_procurement_full_details(trade_id)`: calls API for dates/category, parses HTML for title/description/contacts. Returns dict with detailed fields.
- `parse_and_format_date(raw_string)`: **critical**—converts any date format to `DD.MM.YYYY` or `DD.MM.YYYY HH:MM`. Uses regex patterns + Russian month names. Returns `None` if unparseable (log warning).
- `normalize_category(raw_text)`: regex-based normalization. Maps raw category text to canonical labels via rules in `category_normalizer.py`.

## Cache & State Management
- **Format**: `procurements_cache.json` = JSON list of procurement dicts OR `{"data": [...]}` (backward compatible via `load_cache()`).
- **Atomic writes**: `save_cache(data)` uses single `json.dump()` to prevent partial writes.
- **Caching issue**: when updating procurements, always call `save_cache()` after modifications, or use `/refresh` endpoint for async update.
- **Global state**: `parsing_status` dict tracks current parsing progress (`is_parsing|progress|current|total|message`). Check before starting new parse to avoid race conditions.

## Common Workflows
1. **Add new API field to procurement:** update `fetch_procurements_from_api()` dict construction (line ~625), then `fetch_procurement_full_details()` parser, then `save_cache()` call.
2. **Fix date parsing:** add pattern to `parse_and_format_date()` formats list (line ~765). Test via `/debug/dates/{id}`.
3. **Improve document detection:** edit `fetch_documents_for_procurement_authenticated()` or `fetch_documents_from_public_page()`. Check via `/test-real-documents/{id}`.
4. **Tweak category mapping:** edit `category_normalizer.py` rules (line ~25). Update category icons in `/api/categories` route.
5. **Diagnose auth issues:** run `/debug-auth` → check logs → inspect `runtime_cookies.json` if needed.

## Gotchas & Non-obvious Patterns
- **Date validation**: some API dates are empty; HTML parse must fallback. Order: API date → HTML → search text patterns.
- **Fast-mode**: `?fast=true` query param skips documents/full_details to speed up list refresh (~3s vs ~2min). Use in UI "quick refresh" button.
- **Documents deduplication**: public page parser can return duplicates (same URL, different parse paths). `fetch_documents_for_procurement_authenticated()` dedupes by `download_url`.
- **Category inference**: if category empty, defaults to "Прочее". Admin page lets map category IDs → names, applies retroactively to cache.
- **Threading**: `/refresh` uses daemon thread; sets `parsing_status['is_parsing']=True` at start, `False` in finally block. UI polls `/api/parsing-status` for progress.
- **SSL disabled**: `session.verify=False` is required (server has self-signed cert). Do NOT remove.

## Endpoints Cheat Sheet
| Route | Method | Purpose | Notes |
|-------|--------|---------|-------|
| `/refresh?fast=true&pages=5` | GET | Async parse (bg thread) | returns immediately, check `/api/parsing-status` |
| `/api/procurements` | GET | All cached procurements | large response (~1-2MB) |
| `/api/categories` | GET | Distinct categories + counts | extracted from cache, not API |
| `/api/procurement/{id}/info` | GET | Live-fetch single procurement details | calls `fetch_procurement_full_details` |
| `/api/procurement/{id}/documents` | GET | Fetch docs for procurement | calls `fetch_documents_for_procurement_authenticated` |
| `/api/procurement/{id}/lots` | GET | Fetch lots (line items) | calls `fetch_procurement_lots` |
| `/download-procurement-documents/{id}` | GET | Download docs as ZIP | filters `real_document=True` |
| `/download-all` | GET | Export all to CSV | streaming response |
| `/admin/categories` | GET | Category mapping UI | edit `inferred_category_map.json` |
| `/debug-auth` | GET | Check credentials | returns `authenticated`, `test_api_status` |
| `/debug/dates/{id}` | GET | Show date parsing results | useful for debugging date issues |
| `/test-real-documents/{id}` | GET | Show all docs found for procurement | compare `real_documents` vs `all_documents` |

## When Making Changes
1. **Always test date parsing:** new date format? add to `parse_and_format_date()` then verify via `/debug/dates/{id}`.
2. **Preserve delays:** never remove `time.sleep()` calls in fetch loops.
3. **Maintain backward compatibility:** cache format supports both `[]` and `{"data":[]}`. When adding fields, ensure `load_cache()` still works.
4. **Log at INFO level:** use `logger.info(f"... {variable}...")` for network steps, doc counts, parsing progress. Helps debugging.
5. **Check cookies before mass requests:** run `/debug-auth` first. If 401, cookies expired—advise user to update via `/api/admin/cookies`.
6. **Update both API fetch AND HTML fallback:** most fields have two sources (API → HTML backup). Keep both current.
7. **Test in fast-mode:** ensure changes don't break `fast_mode=True` code paths (no docs/full_details fetches).
