import os
import requests
import json
from tenacity import retry, stop_after_attempt, wait_exponential

class OpenRouterClient:
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.model = os.getenv("OPENROUTER_MODEL", "google/gemma-2-9b-it:free")
        self.base_url = "https://openrouter.ai/api/v1"
        
        if not self.api_key or self.api_key.startswith("sk-or-v1-") is False:
            raise ValueError(
                "❌ Неверный формат OPENROUTER_API_KEY!\n"
                "   Должен начинаться с 'sk-or-v1-' и быть без кавычек/пробелов.\n"
                f"   Текущее значение (первые 10 симв.): '{self.api_key[:10]}'"
            )
    
    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=5))
    def summarize(self, text: str, filename: str, context: str = "document") -> str:
        prompt = f"""Проанализируй {context} "{filename}" и создай структурированное саммари на русском языке:

1. Основная тема
2. Ключевые тезисы (макс. 5)
3. Важные данные
4. Выводы

Текст:
{text[:4000]}"""

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://github.com",  # ⚠️ ОБЯЗАТЕЛЬНО для бесплатных моделей
                    "X-Title": "Drive Summarizer"           # ⚠️ ОБЯЗАТЕЛЬНО
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 400,
                    "temperature": 0.3
                },
                timeout=25
            )
            
            # Детальное логирование ошибок
            if response.status_code != 200:
                error_detail = response.json() if response.content else {"status": response.status_code}
                print(f"\n⚠️  OpenRouter error ({response.status_code}):")
                print(f"   Model: {self.model}")
                print(f"   Response: {json.dumps(error_detail, indent=2, ensure_ascii=False)[:300]}")
                
                # Специфичные подсказки
                if response.status_code == 401:
                    print("   💡 Причина: Неверный или отсутствующий API-ключ")
                elif response.status_code == 403:
                    print("   💡 Причина: Отсутствуют заголовки HTTP-Referer/X-Title (требуются для бесплатных моделей)")
                elif response.status_code == 429:
                    print("   💡 Причина: Превышена квота бесплатных запросов (лимит ~200/день)")
                
                response.raise_for_status()
            
            return response.json()["choices"][0]["message"]["content"].strip()
        
        except requests.exceptions.Timeout:
            return "⚠️ Таймаут запроса к LLM (попробуйте позже)"
        except Exception as e:
            return f"⚠️ Ошибка LLM: {str(e)[:150]}"