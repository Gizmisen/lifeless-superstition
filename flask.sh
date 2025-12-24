#!/bin/bash
# Скрипт для запуска Flask и сохранения его работы даже после закрытия VSCode/терминала

cd "$(dirname "$0")" || exit 1

# Проверяем аргументы
case "${1:-run}" in
    run|start)
        echo "🚀 Запуск Flask сервера..."
        # Убиваем старые процессы
        pkill -9 -f "flask_forever" 2>/dev/null || true
        pkill -9 -f "python.*app.py" 2>/dev/null || true
        sleep 1
        
        # Запускаем в фоне с сохранением процесса
        nohup ./flask_forever.sh > /tmp/forever_startup.log 2>&1 &
        MANAGER_PID=$!
        echo "Manager PID: $MANAGER_PID"
        
        sleep 3
        
        # Проверяем что запустилось
        if curl -s http://127.0.0.1:5002/health >/dev/null 2>&1; then
            echo "✅ Flask запущен и работает!"
            echo ""
            echo "🌐 Откройте в браузере: http://127.0.0.1:5002"
            echo ""
            echo "📝 Для просмотра логов:"
            echo "   tail -f /tmp/flask_24h.log"
            echo ""
            echo "🛑 Для остановки:"
            echo "   pkill -f flask_forever"
        else
            echo "⚠️  Проверка не удалась. Смотрите логи:"
            tail -20 /tmp/forever_startup.log
            exit 1
        fi
        ;;
    
    status)
        echo "🔍 Проверка статуса Flask..."
        if curl -s http://127.0.0.1:5002/health >/dev/null 2>&1; then
            curl -s http://127.0.0.1:5002/health | python3 -c "
import sys, json
d = json.load(sys.stdin)
print(f\"✅ Статус: {d['status']}\")
print(f\"🕐 Uptime: {d['uptime_seconds']}s\")
print(f\"📦 Кэш: {d['cache']['records_count']} записей\")
print(f\"💾 Размер: {d['cache']['size_mb']} MB\")
print(f\"CPU: {d['system']['cpu_percent']}%\")
print(f\"Memory: {d['system']['memory_percent']}%\")
"
        else
            echo "❌ Flask не отвечает на http://127.0.0.1:5002"
            exit 1
        fi
        ;;
    
    stop)
        echo "🛑 Остановка Flask..."
        pkill -f flask_forever
        pkill -f "python.*app.py"
        sleep 1
        echo "✅ Сервер остановлен"
        ;;
    
    logs)
        echo "📝 Логи Flask Forever:"
        tail -f /tmp/flask_24h.log
        ;;
    
    app-logs)
        echo "📝 Логи Flask приложения:"
        tail -f /tmp/flask_app.log
        ;;
    
    *)
        cat << EOF
⚙️  Flask Manager - управление сервером QPartners

Использование:
  ./flask.sh run       - Запустить сервер
  ./flask.sh status    - Проверить статус
  ./flask.sh stop      - Остановить сервер
  ./flask.sh logs      - Смотреть логи скрипта
  ./flask.sh app-logs  - Смотреть логи Flask
  ./flask.sh help      - Этот текст

Примеры:
  ./flask.sh run
  ./flask.sh status
  ./flask.sh logs
EOF
        exit 0
        ;;
esac
