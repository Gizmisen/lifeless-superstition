#!/bin/bash
# Скрипт для проверки что Flask постоянно запущен
# Если процесс упал - перезапускает его
# Работает независимо от основного скрипта run_continuous.sh

set -u
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

LOG_FILE="/tmp/flask_keep_alive.log"
PID_FILE="/tmp/flask_keep_alive.pid"
HEALTH_CHECK_INTERVAL=15
RESTART_DELAY=3

# Функция логирования
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG_FILE"
}

# Очистка при выходе
cleanup() {
    log "🛑 Монитор останавливается..."
    exit 0
}

trap cleanup SIGTERM SIGINT EXIT

echo $$ > "$PID_FILE"

log "🚀 Запуск монитора непрерывности Flask (PID: $$)"
log "Интервал проверки: ${HEALTH_CHECK_INTERVAL} сек"

# Начальная очистка - убиваем старый Flask процесс если он был
pkill -9 -f "python.*app.py" 2>/dev/null || true
sleep 1

# Проверяем порт
lsof -iTCP:5002 2>/dev/null | awk 'NR>1 {print $2}' | xargs kill -9 2>/dev/null || true
sleep 1

log "🔧 Запуск Flask..."
python app.py >> "$LOG_FILE" 2>&1 &
FLASK_PID=$!
log "✅ Flask запущен (PID: $FLASK_PID)"

# Основной цикл мониторинга
CONSECUTIVE_FAILURES=0
while true; do
    sleep "$HEALTH_CHECK_INTERVAL"
    
    # Проверяем жив ли процесс
    if ! kill -0 "$FLASK_PID" 2>/dev/null; then
        log "❌ Flask процесс завершился (PID $FLASK_PID больше не существует)"
        CONSECUTIVE_FAILURES=$((CONSECUTIVE_FAILURES + 1))
        
        if [ $CONSECUTIVE_FAILURES -ge 5 ]; then
            log "🔴 Слишком много падений. Остановка мониторинга."
            exit 1
        fi
        
        log "⏳ Перезапуск через $RESTART_DELAY сек..."
        sleep "$RESTART_DELAY"
        
        # Убеждаемся что порт свободен
        lsof -iTCP:5002 2>/dev/null | awk 'NR>1 {print $2}' | xargs kill -9 2>/dev/null || true
        sleep 1
        
        log "🔧 Перезапуск Flask..."
        python app.py >> "$LOG_FILE" 2>&1 &
        FLASK_PID=$!
        log "✅ Flask перезапущен (PID: $FLASK_PID)"
        CONSECUTIVE_FAILURES=0
        continue
    fi
    
    # Проверяем /health endpoint
    if curl -s -m 5 http://127.0.0.1:5002/health >/dev/null 2>&1; then
        # Сервер здоров
        CONSECUTIVE_FAILURES=0
        # log "✅ Health check passed"
    else
        log "⚠️  Health check failed"
        CONSECUTIVE_FAILURES=$((CONSECUTIVE_FAILURES + 1))
        
        if [ $CONSECUTIVE_FAILURES -ge 3 ]; then
            log "❌ Flask не отвечает. Перезапускаем..."
            kill -9 "$FLASK_PID" 2>/dev/null || true
            sleep "$RESTART_DELAY"
            
            # Очищаем порт
            lsof -iTCP:5002 2>/dev/null | awk 'NR>1 {print $2}' | xargs kill -9 2>/dev/null || true
            sleep 1
            
            log "🔧 Запуск Flask..."
            python app.py >> "$LOG_FILE" 2>&1 &
            FLASK_PID=$!
            log "✅ Flask запущен (PID: $FLASK_PID)"
            CONSECUTIVE_FAILURES=0
        fi
    fi
done
