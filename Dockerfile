FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=ru_RU.UTF-8 \
    LANGUAGE=ru_RU:ru \
    LC_ALL=ru_RU.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# Установка локалей + зависимости
RUN apt-get update && apt-get install -y --no-install-recommends \
    locales curl ca-certificates tzdata \
    tesseract-ocr tesseract-ocr-rus tesseract-ocr-eng libtesseract-dev libleptonica-dev \
    poppler-utils \
    libjpeg62-turbo libpng16-16 libtiff6 zlib1g \
    libmagic1 \
    && echo "ru_RU.UTF-8 UTF-8" > /etc/locale.gen \
    && locale-gen ru_RU.UTF-8 \
    && update-locale LANG=ru_RU.UTF-8 \
    && rm -rf /var/lib/apt/lists/* \
    && ln -sf /usr/share/zoneinfo/Europe/Moscow /etc/localtime \
    && dpkg-reconfigure -f noninteractive tzdata

# Создаём пользователя ДО создания директорий
RUN useradd -m -u 1000 appuser

# Создаём директории с правильным владельцем
RUN mkdir -p /app/input /app/output && \
    chown -R appuser:appuser /app/input /app/output && \
    chmod -R 755 /app/input /app/output

WORKDIR /app

# Устанавливаем зависимости от root
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код с правильными правами
COPY --chown=appuser:appuser . /app

# Переключаемся на appuser ДО копирования entrypoint
USER appuser

COPY --chown=appuser:appuser entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import sys; sys.exit(0)" || exit 1

ENTRYPOINT ["/entrypoint.sh"]
CMD ["python", "main.py"]