# modulus/stage1_create_raw_json.py

import os
import json
from backend.modulus.csv_parser import parse_csv_to_json
from backend.modulus.role_extractor import extract_roles_from_transcription


def read_txt_if_exists(path: str):
    """
    Читает txt файл если он существует
    """
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    return None


def find_file_by_extension(folder: str, extensions: tuple):
    """
    Ищет первый файл с указанным расширением в папке
    """
    for file in os.listdir(folder):
        if file.lower().endswith(extensions):
            return os.path.join(folder, file)

    return None


def create_stage1_json(
    client_dir: str,
    date: str,
    client_name: str,
    project_type: str,
    output_path: str = None
):
    """
    Создаёт JSON этапа 1
    """

    # --- TXT файлы ---
    primary_request = read_txt_if_exists(
        os.path.join(client_dir, "request.txt")
    )

    additional_request = read_txt_if_exists(
        os.path.join(client_dir, "additional.txt")
    )

    transcription = read_txt_if_exists(
        os.path.join(client_dir, "call.txt")
    )

    # --- очистка транскрипции ---
    if transcription:
        transcription = transcription.strip()
        transcription = transcription.replace("\t", " ")
        transcription = transcription.replace("\n", " ")
        transcription = " ".join(transcription.split())

    # --- CSV смета ---
    csv_path = find_file_by_extension(client_dir, (".csv",))

    estimate = None

    if csv_path:
        estimate = parse_csv_to_json(csv_path)

    # --- роли ---
    roles = extract_roles_from_transcription(
        os.path.join(client_dir, "call.txt")
    )

    # --- итоговый JSON ---
    result = {
        "date": date,
        "client_name": client_name,
        "project_type": project_type,
        "primary_request": primary_request,
        "additional_request": additional_request,
        "transcription": transcription,
        "roles": roles,
        "estimate": estimate
    }

    # --- сохранение ---
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        print(f"✅ Stage 1 JSON сохранён: {output_path}")

    return result