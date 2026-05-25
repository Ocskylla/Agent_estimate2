import requests
from backend.config import API_KEY, LLM_URL

class LLM:
    def chat(self, prompt: str):
        response = requests.post(
            LLM_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model":"mistralai/mistral-medium-3-5",  # уточни модель в polza
                # openai/gpt-5.5
                # google/gemini-3.1-flash-lite
                # mistralai/mistral-medium-3-5
                # x-ai/grok-4.3
                # qwen/qwen3.5-plus-20260420
                # x-ai/grok-4.20
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3
            }
        )

        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]