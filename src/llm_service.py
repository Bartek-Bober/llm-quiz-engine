import json
import os
from typing import Optional
import httpx
from dotenv import load_dotenv

from src.models import Question, Evaluation

load_dotenv()

class OpenRouterClient:
    def __init__(self, api_key: Optional[str] = None, model: str = "openai/gpt-4o-mini", timeout: float = 30.0):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY nie ustawiony. "
                "Ustaw zmienną środowiskową lub przekaż api_key."
            )
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = model
        self.timeout = timeout

    def _parse_json_response(self, content: str, response_model):
        if content is None:
            raise ValueError("Model nie zwrócił odpowiedzi (content is None)")

        try:
            start_idx = content.find('{')
            
            if start_idx != -1:
                end_idx = content.rfind('}') + 1
               
                if end_idx > start_idx:
                    json_str = content[start_idx:end_idx]
             
                else:
                    json_str = content[start_idx:]
                    
                data = json.loads(json_str)
                
               
                if response_model == Evaluation and "score" in data:
                    if not (0 <= data["score"] <= 10):
                        raise ValueError(f"Score musi być między 0 a 10. Otrzymano: {data['score']}")
                
          
                result = response_model(**data)
                return result
            else:
                raise ValueError("Nie znaleziono JSON w odpowiedzi")
        except json.JSONDecodeError as e:
            raise ValueError(f"Błąd parsowania JSON: {e}")

    def generate_question(self, topic: str, difficulty: str) -> Question:

        if not topic or not isinstance(topic, str):
            raise ValueError("Temat (topic) nie może być pusty.")
        if difficulty not in ['easy', 'medium', 'hard']:
            raise ValueError("Poziom trudności musi być 'easy', 'medium' lub 'hard'.")

        prompt = f"""Wygeneruj pytanie quizowe w formacie JSON.
Temat: {topic}
Poziom trudności: {difficulty}
Zwróć odpowiedź WYŁĄCZNIE w tym formacie JSON (bez dodatkowego tekstu):
{{
    "topic": "{topic}",
    "difficulty": "{difficulty}",
    "question_text": "pytanie tutaj",
    "hint": "podpowiedź tutaj"
}}"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/yourusername/ai-quiz-master",
            "X-Title": "AI Quiz Master"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "Jesteś nauczycielem programowania. Generujesz pytania quizowe w formacie JSON."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 500
        }

        response = httpx.post(f"{self.base_url}/chat/completions", json=payload, headers=headers, timeout=self.timeout)
        response.raise_for_status()

        result = response.json()
        content = result["choices"][0]["message"]["content"]
        return self._parse_json_response(content, Question)

    def evaluate_answer(self, question: str, user_answer: str) -> Evaluation:
        # Walidacja pytania i odpowiedzi
        if not question or not isinstance(question, str):
            raise ValueError("Pytanie (question) nie może być puste.")
        if not user_answer or not isinstance(user_answer, str):
            raise ValueError("Odpowiedź (user_answer) nie może być pusta.")

        prompt = f"""Oceń odpowiedź ucznia. Zwróć odpowiedź w formacie JSON.
Pytanie: {question}
Odpowiedź ucznia: {user_answer}
Zwróć odpowiedź WYŁĄCZNIE w tym formacie JSON (bez dodatkowego tekstu):
{{
    "is_correct": true lub false,
    "score": liczba od 0 do 10,
    "explanation": "wyjaśnienie oceny",
    "correct_answer": "poprawna odpowiedź lub pełne wyjaśnienie",
    "learning_tip": "edukacyjna wskazówka dla ucznia"
}}"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/yourusername/ai-quiz-master",
            "X-Title": "AI Quiz Master"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "Jesteś mentorem. Oceniasz odpowiedzi uczniów w formacie JSON. Bądź konstruktywny i edukacyjny."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        try:
            response = httpx.post(f"{self.base_url}/chat/completions", json=payload, headers=headers, timeout=self.timeout)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise ValueError(f"Błąd API ({e.response.status_code}): {e.response.text}")
        except httpx.RequestError as e:
            raise ValueError(f"Błąd połączenia z API: {e}")

        result = response.json()
        content = result["choices"][0]["message"]["content"]
        return self._parse_json_response(content, Evaluation)

_client: Optional[OpenRouterClient] = None

def get_client() -> OpenRouterClient:
    global _client
    if _client is None:
        _client = OpenRouterClient()
    return _client

def generate_question(topic: str, difficulty: str) -> Question:
    client = get_client()
    return client.generate_question(topic, difficulty)

def evaluate_answer(question: str, user_answer: str) -> Evaluation:
    client = get_client()
    return client.evaluate_answer(question, user_answer)