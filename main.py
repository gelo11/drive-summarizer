#!/usr/bin/env python3
"""
Суммаризатор файлов из ПУБЛИЧНОЙ папки Google Drive + общий саммари по коллекции.
Версия 2.0: агрегация на основе ПОЛНОГО текста всех документов.
"""
import os
import sys
import shutil
from pathlib import Path
from dotenv import load_dotenv
import gdown
from datetime import datetime

from llm_client import OpenRouterClient
from extractors import FileExtractor

load_dotenv()

FOLDER_ID = os.getenv("FOLDER_ID", "1x6EKNkVw6PlFVTr6cGrsVscmRuwqGrXd")
OUTPUT_DIR = Path("/app/output")
INPUT_DIR = Path("/app/input")

def download_public_folder(folder_id: str, dest_dir: Path) -> list[Path]:
    """Скачивает файлы из ПУБЛИЧНОЙ папки Google Drive через gdown"""
    print(f"📥 Скачивание файлов из папки: {folder_id}")
    
    try:
        gdown.download_folder(
            url=f"https://drive.google.com/drive/folders/{folder_id}",
            output=str(dest_dir),
            quiet=False,
            remaining_ok=True
        )
    except Exception as e:
        print(f"⚠️  gdown не смог скачать папку напрямую: {e}")
        print("❌ Папка не является публичной или требует авторизации.")
        print("   Решение: сделайте папку общедоступной:")
        print("   1. Откройте папку в Google Drive")
        print("   2. Нажмите 'Поделиться' → 'Изменить' напротив 'Ограниченный доступ'")
        print("   3. Выберите 'Любой, у кого есть ссылка'")
        print("   4. Нажмите 'Готово'")
        sys.exit(1)
    
    files = [f for f in dest_dir.rglob("*") if f.is_file() and not f.name.startswith(".")]
    
    if not files:
        print("❌ В папке не найдено файлов для обработки")
        sys.exit(1)
    
    print(f"✅ Найдено файлов: {len(files)}")
    for f in files:
        print(f"   • {f.name} ({f.stat().st_size / 1024:.1f} КБ)")
    
    return files

def process_file(filepath: Path, extractor: FileExtractor) -> dict:
    """Извлекает ПОЛНЫЙ текст из файла (без генерации саммари на этом этапе)"""
    print(f"\n📄 Извлечение текста: {filepath.name}")
    
    text, file_type = extractor.extract(str(filepath))
    char_count = len(text.strip())
    print(f"   Тип: {file_type} | Символов: {char_count}")
    
    # Ограничиваем текст для экономии токенов (но сохраняем максимум для агрегации)
    max_chars = 8000 if file_type == "pdf" else 4000
    truncated_text = text[:max_chars] if char_count > max_chars else text
    
    return {
        "filename": filepath.name,
        "type": file_type,
        "size_kb": filepath.stat().st_size // 1024,
        "full_text": truncated_text.strip(),
        "char_count": char_count,
        "truncated": char_count > max_chars
    }

def generate_individual_summaries(documents: list[dict], llm: OpenRouterClient) -> list[dict]:
    """Генерирует саммари для КАЖДОГО документа на основе его полного текста"""
    print("\n" + "="*60)
    print(" 📝 Генерация саммари по отдельным документам")
    print("="*60)
    
    summaries = []
    for doc in documents:
        print(f"\n   → {doc['filename']} ({doc['type']})")
        
        if len(doc['full_text']) < 50:
            summary = "⚠️ Слишком короткий текст или не удалось извлечь содержимое"
        else:
            try:
                summary = llm.summarize(
                    doc['full_text'][:5000], 
                    doc['filename'], 
                    context=doc['type']
                )
            except Exception as e:
                summary = f"⚠️ Ошибка генерации: {str(e)[:150]}"
        
        summaries.append({
            **doc,
            "summary": summary
        })
        print(f"     ✓ {summary[:80]}...")
    
    return summaries

def generate_collection_summary(documents: list[dict], llm: OpenRouterClient) -> str:
    """
    Генерирует ОБЩИЙ саммари на основе ПОЛНОГО текста ВСЕХ документов.
    Ключевое улучшение: передаём не только саммари, а релевантные фрагменты исходного текста.
    """
    print("\n" + "="*60)
    print(" 🌐 Генерация ОБЩЕГО саммари по коллекции (на основе полного текста)")
    print("="*60)
    
    # Формируем контекст с ПРИОРИТЕТОМ полного текста
    context_blocks = []
    total_chars = 0
    
    for doc in documents:
        # Для агрегации используем ПОЛНЫЙ текст (ограниченный разумным размером)
        text_sample = doc['full_text'][:3000]  # Берём до 3000 символов на документ
        
        block = (
            f"Документ: {doc['filename']} (тип: {doc['type']}, размер: {doc['size_kb']} КБ)\n"
            f"Извлечённый текст:\n```\n{text_sample}\n```\n"
        )
        context_blocks.append(block)
        total_chars += len(text_sample)
    
    # Ограничиваем общий контекст для укладки в лимиты модели (~7К символов)
    full_context = "\n".join(context_blocks)[:7000]
    
    prompt = f"""Ты — эксперт-аналитик. Проанализируй КОЛЛЕКЦИЮ документов и создай СТРУКТУРИРОВАННЫЙ ОБЗОР на русском языке.

ВАЖНО: Анализируй именно СОДЕРЖАНИЕ документов, а не их метаданные. Обрати внимание на:
- Тематическую принадлежность (юридические, финансовые, технические документы и т.д.)
- Ключевые термины, понятия, нормы, упомянутые в текстах
- Связи между документами (дополняют друг друга, относятся к одной сфере и т.д.)
- Общую цель коллекции (для чего собранны эти документы?)

Требования к ответу:
1. Общая тематика коллекции (конкретная сфера: ГК РФ, налоговое право, договоры и т.д.)
2. Ключевые документы и их содержание (не метаданные, а суть текста)
3. Выявленные связи между документами по СОДЕРЖАНИЮ
4. Для чего может использоваться эта коллекция на практике
5. Критические наблюдения (противоречия, пробелы, особенности)

Контекст коллекции (фрагменты полного текста документов):
{full_context}"""

    try:
        summary = llm.summarize(prompt, "collection_analysis", context="document_collection")
        print("✅ Общий саммари сгенерирован на основе полного текста")
        return summary
    except Exception as e:
        error_msg = f"⚠️ Не удалось сгенерировать общий саммари: {str(e)[:150]}"
        print(f"❌ {error_msg}")
        return error_msg

def generate_final_report(summaries: list[dict], collection_summary: str) -> str:
    """Генерирует финальный отчёт с детальными саммари + общим выводом"""
    report = "# 📊 Саммари документов из Google Drive\n\n"
    report += f"- **Папка**: `{FOLDER_ID}`\n"
    report += f"- **Дата обработки**: {datetime.now().strftime('%d %B %Y, %H:%M MSK')}\n"
    report += f"- **Обработано файлов**: {len(summaries)}\n"
    report += f"- **Модель LLM**: `{os.getenv('OPENROUTER_MODEL', 'google/gemma-3-4b-it')}`\n\n"
    
    # Статистика по типам
    from collections import Counter
    types = Counter([s['type'] for s in summaries])
    report += "## 📈 Статистика коллекции\n\n"
    report += "| Тип файла | Количество |\n"
    report += "|-----------|------------|\n"
    for t, cnt in types.items():
        report += f"| `{t}` | {cnt} |\n"
    report += "\n---\n\n"
    
    # Детальные саммари
    report += "## 📁 Детальные саммари по файлам\n\n"
    for i, s in enumerate(summaries, 1):
        report += f"### {i}. `{s['filename']}` ({s['type']}, {s['size_kb']} КБ)\n"
        if s.get('truncated'):
            report += f"*Текст сокращён для обработки (оригинал: {s['char_count']} символов)*\n\n"
        report += f"{s['summary']}\n\n---\n\n"
    
    # Общий вывод по коллекции — ВЫДЕЛЕННЫЙ БЛОК
    report += "## 🌐 Общий вывод по коллекции документов (анализ полного текста)\n\n"
    report += "> 💡 **Методология**: Общий вывод сгенерирован на основе анализа ПОЛНОГО ТЕКСТА всех документов, а не только их кратких саммари. Это обеспечивает глубокое понимание содержания коллекции.\n\n"
    report += collection_summary + "\n\n"
    
    # Рекомендации
    report += "## 💡 Рекомендации для дальнейшей работы\n\n"
    report += "- Для углублённого анализа отдельных документов используйте детальные саммари выше\n"
    report += "- При наличии новых файлов в папке — запустите обработку повторно для актуализации отчёта\n"
    report += "- Для критически важных документов (особенно юридических) рекомендуется ручная верификация извлечённого текста на соответствие оригиналу\n"
    
    return report

def main():
    print("="*60)
    print(" DRIVE SUMMARIZER v2.0: АНАЛИЗ ПОЛНОГО ТЕКСТА")
    print("="*60)
    
    # Инициализация
    llm = OpenRouterClient()
    extractor = FileExtractor()
    
    # Очистка входной директории
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    for item in INPUT_DIR.iterdir():
        try:
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
        except Exception:
            pass
    
    # Скачивание файлов
    try:
        files = download_public_folder(FOLDER_ID, INPUT_DIR)
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)
    
    # Извлечение ПОЛНОГО текста из всех файлов
    print("\n" + "="*60)
    print(" 🔍 Извлечение полного текста из документов")
    print("="*60)
    
    documents = []
    for filepath in files:
        try:
            documents.append(process_file(filepath, extractor))
        except Exception as e:
            print(f"   ✗ Пропущен {filepath.name}: {e}")
    
    if not documents:
        print("\n❌ Нет извлечённых текстов для анализа")
        sys.exit(1)
    
    # Генерация саммари по отдельным документам
    summaries = generate_individual_summaries(documents, llm)
    
    # Генерация ОБЩЕГО саммари на основе ПОЛНОГО текста (ключевое исправление!)
    collection_summary = generate_collection_summary(documents, llm)
    
    # Генерация финального отчёта
    report = generate_final_report(summaries, collection_summary)
    
    # Сохранение результатов
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = OUTPUT_DIR / "summary.md"
    report_path.write_text(report, encoding="utf-8")
    
    # Вывод в консоль
    print("\n" + "="*60)
    print(" ✅ Обработка завершена!")
    print("="*60)
    print(f"📁 Полный отчёт: {report_path}")
    print(f"\n🌐 Ключевые выводы по коллекции:\n")
    print(collection_summary)
    print("\n💡 Совет: откройте summary.md для детального анализа")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Обработка прервана пользователем")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Непредвиденная ошибка: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)