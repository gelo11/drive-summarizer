# 📊 Drive Summarizer — Автоматический анализ документов из Google Drive

[![Docker](https://img.shields.io/badge/Docker-38B2AC?logo=docker&logoColor=white)](https://www.docker.com/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![OpenRouter](https://img.shields.io/badge/OpenRouter-Free_Tier-8A2BE2)](https://openrouter.ai)

Автоматизированный анализ коллекций документов из публичных папок Google Drive с генерацией:
- 📝 Детальных саммари по каждому файлу
- 🌐 **Общего аналитического отчёта по всей коллекции** (на основе полного текста всех документов)
- 📈 Статистики по типам файлов и объёмам

Поддержка изображений с кириллицей (Tesseract OCR), PDF, DOCX, TXT. Работает с бесплатными моделями OpenRouter.

---

## ✨ Возможности

| Фича | Описание |
|------|----------|
| 🌐 **Общий саммари коллекции** | Анализ СОДЕРЖАНИЯ всех документов (не только метаданных) с выявлением связей и общей тематики |
| 🇷🇺 **Поддержка кириллицы** | Распознавание русского текста в изображениях и сканах через Tesseract + `tesseract-ocr-rus` |
| 📁 **Публичные папки без авторизации** | Работа через `gdown` — не требуется настройка Google Cloud Console |
| 🐳 **Готовый Docker-образ** | Полная изоляция зависимостей, запуск одной командой |
| 💰 **Бесплатные LLM** | Использование `google/gemma-3-4b-it` и других бесплатных моделей OpenRouter |
| 📊 **Структурированный отчёт** | Markdown-файл с детальными саммари + общим аналитическим выводом |
| 🔒 **Безопасность** | Запуск от non-root пользователя, игнорирование секретов в `.gitignore` |

---

## 🚀 Быстрый старт

### 1. Клонирование проекта

```bash
git clone https://github.com/gelo11/drive-summarizer.git
cd drive-summarizer
```

### 2. Настройка окружения

```bash
# Создайте .env на основе шаблона
cp .env.example .env

# Вставьте свой OpenRouter API Key (получить: https://openrouter.ai/keys)
nano .env
```

### 3. Запуск обработки

```bash
# Сборка образа (первый запуск ~3 минуты)
docker compose build

# Запуск анализа
docker compose up
```

### 4. Результат

После завершения в папке output/ появится файл:
output/summary.md
