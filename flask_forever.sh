#!/bin/bash
# Простой и надёжный скрипт для запуска Flask 24/7
# Проверяет каждые 20 сек что Flask работает
# Если упадёт - автоматически перезапускает

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

LOG_FILE="/tmp/flask_24h.log"
HEALTH_CHECK_URL="http://127.0.0.1:5002/health"
HEALTH_CHECK_INTERVAL=20
RESTART_DELAY=3
FLASK_LOG="/tmp/flask_app.log"

# Функция логирования
log() {
    local msg="[$(date +'%Y-%m-%d %H:%M:%S')] $*"
    echo "$msg" | tee -a "$LOG_FILE"
}

# Функция очистки
cleanup() {
    log "🛑 Завершение работы..."
    pkill -P $$ 2>/dev/null || true
    exit 0
}

trap cleanup SIGTERM SIGINT EXIT

log "🚀 Запуск Flask 24/7 монитор"
log "Проверка здоровья каждые $HEALTH_CHECK_INTERVAL сек"

# Начальная очистка
log "🧹 Очистка старых процессов..."
pkill -9 -f "python.*app.py" 2>/dev/null || true
sleep 1

# Очищаем порт если нужно
if lsof -iTCP:5002 -sTCP:LISTEN 2>/dev/null | grep -q .; then
    lsof -iTCP:5002 -sTCP:LISTEN | awk 'NR>1 {print $2}' | xargs kill -9 2>/dev/null || true
    sleep 1
fi

# Первый запуск
log "🔧 Запуск Flask..."
export PYTHONUNBUFFERED=1
export FLASK_ENV=production
nohup python app.py > "$FLASK_LOG" 2>&1 &
FLASK_PID=$!
log "✅ Flask запущен (PID: $FLASK_PID)"

# Дохэнь прогреву
sleep 3

# Основной цикл
FAILED_CHECKS=0
while true; do
    sleep "$HEALTH_CHECK_INTERVAL"
    
    # Проверяем что процесс всё ещё жив
    if ! kill -0 "$FLASK_PID" 2>/dev/null; then
        log "❌ Flask процесс мёртв! (PID: $FLASK_PID)"
        FAILED_CHECKS=$((FAILED_CHECKS + 1))
        
        if [ $FAILED_CHECKS -ge 10 ]; then
            log "🔴 КРИТИЧЕСКАЯ ОШИБКА: 10 сбойных проверок. Остановка."
            exit 1
        fi
        
        # Перезапуск
        log "⏳ Перезагрузка через $RESTART_DELAY сек..."
        sleep "$RESTART_DELAY"
        
        # Убиваем старые процессы
        pkill -9 -f "python.*app.py" 2>/dev/null || true
        lsof -iTCP:5002 -sTCP:LISTEN 2>/dev/null | awk 'NR>1 {print $2}' | xargs kill -9 2>/dev/null || true
        sleep 1
        
        log "🔧 Перезапуск Flask..."
        nohup python app.py > "$FLASK_LOG" 2>&1 &
        FLASK_PID=$!
        log "✅ Flask перезапущен (PID: $FLASK_PID)"
        
        sleep 3
        FAILED_CHECKS=0
        continue
    fi
    
    # Проверяем health endpoint
    if curl -s -m 5 "$HEALTH_CHECK_URL" >/dev/null 2>&1; then
        # Здоров
        FAILED_CHECKS=0
        # Молчим, чтобы логи не были перегружены
    else
        log "⚠️  Здоровье сервера неизвестно (curl failed)"
        FAILED_CHECKS=$((FAILED_CHECKS + 1))
        
        if [ $FAILED_CHECKS -ge 5 ]; then
            log "⚠️  $FAILED_CHECKS сбойных проверок подряд. Перезагружаем."
            
            log "🔧 Убиваем Flask..."
            kill -9 "$FLASK_PID" 2>/dev/null || true
            sleep "$RESTART_DELAY"
            
            # Убиваем любые остатки
            pkill -9 -f "python.*app.py" 2>/dev/null || true
            sleep 1
            
            log "🔧 Перезапуск Flask..."
            nohup python app.py > "$FLASK_LOG" 2>&1 &
            FLASK_PID=$!
            log "✅ Flask перезапущен (PID: $FLASK_PID)"
            
            sleep 3
            FAILED_CHECKS=0
        fi
    fi
done
