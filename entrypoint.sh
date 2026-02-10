#!/bin/bash
set -e

echo "🚀 Drive Summarizer v1.0"
echo "   Папка: ${FOLDER_ID:-локальная}"
echo "   $(date)"
echo ""

# Validate API key
if [ -z "${OPENROUTER_API_KEY}" ]; then
    echo "❌ Ошибка: не задан OPENROUTER_API_KEY в .env"
    echo "   Создайте .env на основе .env.example"
    exit 1
fi

# Create output dir
mkdir -p /app/output

exec "$@"