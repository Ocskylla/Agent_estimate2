import re


def extract_roles_from_transcription(file_path: str):
    """
    Извлекает уникальные роли (участников диалога) из транскрипции.

    Поддерживаемый формат строки:
        00:01:23    Имя Фамилия    текст
        или
        00:01:23\tИмя Фамилия\tтекст

    Возвращает:
        list[str] — список уникальных участников
    """

    if not file_path:
        return []

    roles = set()

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:

            line = line.strip()
            if not line:
                continue

            # пропускаем заголовок файла
            if "Транскрипция записи" in line:
                continue

            # убираем таймкод в начале строки
            line = re.sub(r"^\d{2}:\d{2}:\d{2}", "", line).strip()

            # разделяем по табам или множественным пробелам
            parts = re.split(r"\t+|\s{2,}", line)

            # нам нужен минимум: [имя, текст]
            if len(parts) >= 2:
                speaker = parts[0].strip()

                # фильтрация мусора
                if speaker and not speaker.lower().startswith(("транскрипция", "запись")):
                    roles.add(speaker)

    return sorted(list(roles))