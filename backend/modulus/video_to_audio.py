import os
import subprocess


def find_video_file(client_dir: str):
    """
    Ищет первый попавшийся видео файл в папке клиента
    Поддерживаемые форматы: mp4, avi, mov
    """
    for file in os.listdir(client_dir):
        if file.lower().endswith((".mp4", ".avi", ".mov")):
            return os.path.join(client_dir, file)
    return None


def convert_video_to_audio(video_path: str, output_audio_path: str):
    """
    Конвертирует видео файл в аудио (mp3) с помощью ffmpeg
    """

    subprocess.run([
        "ffmpeg",
        "-i", video_path,        # входной видео файл
        "-vn",                  # отключаем видео поток
        "-acodec", "mp3",       # используем mp3 кодек
        "-y",                   # перезаписывать файл без запроса
        output_audio_path
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def process_client_video(client_dir: str):
    """
    1. Находит видео в папке клиента
    2. Конвертирует его в call.mp3
    3. Сохраняет в ту же папку клиента

    Возвращает путь к аудио или None если видео не найдено
    """

    video_path = find_video_file(client_dir)

    if not video_path:
        return None  # видео нет

    audio_path = os.path.join(client_dir, "call.mp3")

    convert_video_to_audio(video_path, audio_path)

    return audio_path
