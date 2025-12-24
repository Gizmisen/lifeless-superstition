#!/bin/bash
# Запуск Flask с supervisord для надёжного управления процессом

cd /workspaces/codespaces-flask

# Убиваем старые процессы
pkill -9 -f "python.*app.py" 2>/dev/null || true
pkill supervisord 2>/dev/null || true
sleep 2

# Очищаем лок файлы
rm -f /tmp/supervisord.pid /tmp/supervisor.sock

echo "🚀 Запуск Flask с supervisord..."
supervisord -c supervisord.conf -n &

# Даём supervisord время на инициализацию
sleep 3

# Проверяем статус
echo ""
echo "=== Статус Supervisor ==="
supervisorctl -c supervisord.conf status

echo ""
echo "=== Проверка Flask ==="
curl -s http://127.0.0.1:5002/health | python3 -m json.tool | head -10
