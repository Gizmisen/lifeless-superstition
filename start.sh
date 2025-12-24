#!/bin/bash
# Быстрый запуск Flask сервера для закупок QPartners
# Одна команда - и сервер работает 24/7!

cd "$(dirname "$0")" || exit 1

echo "🚀 Запуск QPartners Procurement Parser"
echo "======================================="
echo ""
echo "📋 Что произойдёт:"
echo "  ✅ Flask запустится на http://127.0.0.1:5002"
echo "  ✅ Данные загрузятся из кэша (242 закупки)"
echo "  ✅ Сервер не закроется, будет работать 24/7"
echo "  ✅ При падении - автоматически перезапустится"
echo "  ✅ Каждые 20 сек будет проверяться здоровье"
echo ""
echo "📱 Доступ:"
echo "  - Локально: http://127.0.0.1:5002"
echo "  - Codespaces: https://lifeless-superstition-q7774j5g976pf96rq-5002.app.github.dev"
echo ""
echo "📊 API endpoints:"
echo "  - /api/procurements - все закупки"
echo "  - /api/categories - категории"
echo "  - /health - статус сервера"
echo "  - /sync - дельта-синхронизация"
echo "  - /refresh - полная переработка"
echo ""
echo "📝 Логи:"
echo "  - Flask: tail -f /tmp/flask_app.log"
echo "  - Монитор: tail -f /tmp/flask_24h.log"
echo ""

# Убиваем старые процессы
pkill -9 -f "flask_forever" 2>/dev/null || true
pkill -9 -f "python.*app.py" 2>/dev/null || true
pkill supervisord 2>/dev/null || true
sleep 1

# Запускаем скрипт
./flask_forever.sh &

sleep 3

# Проверяем что запустилось
if curl -s http://127.0.0.1:5002/health >/dev/null 2>&1; then
    echo "✅ Сервер запущен и готов!"
    echo ""
    echo "🎉 Готово! Сейчас откройте в браузере:"
    echo "   http://127.0.0.1:5002"
    echo ""
    echo "🛑 Для остановки: pkill -f flask_forever"
else
    echo "⚠️  Сервер не ответил. Проверьте логи:"
    echo "   tail -f /tmp/flask_24h.log"
    echo "   tail -f /tmp/flask_app.log"
fi
