#!/bin/bash
# Скрипт для непрерывного запуска Flask сервера с автоперезапуском при падении
# Логирование всех операций для диагностики

set -u
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

LOG_FILE="/tmp/flask_continuous.log"
PID_FILE="/tmp/flask_server.pid"
MAX_RESTARTS=10
RESTART_DELAY=5
WINDOW_TIME=300  # Окно в 5 минут для подсчёта рестартов

# Функция логирования
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG_FILE"
}

# Очистка при выходе
cleanup() {
    log "🛑 Остановка сервера..."
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if kill -0 "$PID" 2>/dev/null; then
            kill "$PID" 2>/dev/null || true
            sleep 2
            kill -9 "$PID" 2>/dev/null || true
        fi
        rm -f "$PID_FILE"
    fi
    log "✅ Сервер остановлен"
    exit 0
}

trap cleanup SIGTERM SIGINT EXIT

log "🚀 Запуск непрерывного Flask сервера"
log "Конфиг: PORT=5002, LOG=$LOG_FILE, PID=$PID_FILE"

# Начальная очистка
log "🧹 Начальная очистка старых процессов..."
pkill -9 -f "python.*app.py" 2>/dev/null || true
pkill -9 -f "run_continuous" 2>/dev/null || true
lsof -iTCP:5002 -sTCP:LISTEN 2>/dev/null | awk 'NR>1 {print $2}' | xargs kill -9 2>/dev/null || true
rm -f "$PID_FILE"
sleep 2

RESTART_COUNT=0
RESTART_WINDOW_START=$(date +%s)

while true; do
    # ОЧИСТКА: убиваем ВСЕ старые процессы на порту 5002
    log "🧹 Очистка портов..."
    lsof -iTCP:5002 -sTCP:LISTEN 2>/dev/null | awk 'NR>1 {print $2}' | xargs kill -9 2>/dev/null || true
    sleep 1
    
    # Проверяем окно рестартов
    CURRENT_TIME=$(date +%s)
    if [ $((CURRENT_TIME - RESTART_WINDOW_START)) -gt $WINDOW_TIME ]; then
        RESTART_COUNT=0
        RESTART_WINDOW_START=$CURRENT_TIME
    fi
    
    # Если слишком много рестартов в окне — выходим
    if [ $RESTART_COUNT -ge $MAX_RESTARTS ]; then
        log "❌ КРИТИЧЕСКАЯ ОШИБКА: $MAX_RESTARTS рестартов за $WINDOW_TIME сек. Остановка."
        exit 1
    fi
    
    log "▶️  Попытка запуска #$((RESTART_COUNT + 1)) (макс. $MAX_RESTARTS за $WINDOW_TIME сек)"
    
    # Убиваем старый процесс если остался
    if [ -f "$PID_FILE" ]; then
        OLD_PID=$(cat "$PID_FILE")
        if kill -0 "$OLD_PID" 2>/dev/null; then
            log "⚠️  Остаётся старый процесс $OLD_PID, убиваем..."
            kill -9 "$OLD_PID" 2>/dev/null || true
        fi
    fi
    
    # Запускаем Flask
    log "🔧 Запуск Python app.py..."
    nohup python app.py >> "$LOG_FILE" 2>&1 &
    FLASK_PID=$!
    echo "$FLASK_PID" > "$PID_FILE"
    log "✅ Flask запущен (PID: $FLASK_PID)"
    
    # Ждём инициализации
    sleep 2
    
    # Проверяем что процесс жив
    if ! kill -0 "$FLASK_PID" 2>/dev/null; then
        log "❌ Flask упал при запуске (PID $FLASK_PID больше не существует)"
        RESTART_COUNT=$((RESTART_COUNT + 1))
        log "⏳ Ждём $RESTART_DELAY сек перед перезапуском..."
        sleep "$RESTART_DELAY"
        continue
    fi
    
    # Проверяем доступ к /health каждые 10 сек
    HEALTH_FAIL_COUNT=0
    while kill -0 "$FLASK_PID" 2>/dev/null; do
        if curl -s -m 5 http://127.0.0.1:5002/health >/dev/null 2>&1; then
            # Сервер живой и отвечает
            HEALTH_FAIL_COUNT=0
        else
            HEALTH_FAIL_COUNT=$((HEALTH_FAIL_COUNT + 1))
            if [ $HEALTH_FAIL_COUNT -gt 3 ]; then
                log "⚠️  /health недоступен 4 раза подряд. Перезапускаем Flask..."
                break
            fi
        fi
        sleep 10
    done
    
    # Здесь процесс либо умер, либо мы его убили
    if ! kill -0 "$FLASK_PID" 2>/dev/null; then
        log "❌ Flask процесс завершился или не отвечает"
    else
        log "🔄 Принудительная остановка Flask (PID: $FLASK_PID)..."
        kill -9 "$FLASK_PID" 2>/dev/null || true
    fi
    
    RESTART_COUNT=$((RESTART_COUNT + 1))
    log "⏳ Ждём $RESTART_DELAY сек перед перезапуском..."
    sleep "$RESTART_DELAY"
done
