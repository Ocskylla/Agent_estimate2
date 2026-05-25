import requests
from config import API_KEY, TRANSCRIBE_URL
# Конвертация аудио в транскрипцию
class Transcriber:
    def transcribe(self, audio_path: str):
        with open(audio_path, "rb") as f:
            response = requests.post(
                TRANSCRIBE_URL,
                headers={
                    "Authorization": f"Bearer {API_KEY}"
                },
                files={
                    "file": f
                },
                data={
                    "model": "whisper-1"
                }
            )

        response.raise_for_status()
        return response.json()