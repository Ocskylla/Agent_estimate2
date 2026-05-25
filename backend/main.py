import os
import json

from modulus.estimate_to_xlsx import estimate_to_xlsx

from modulus.transcriber import Transcriber
from modulus.video_to_audio import process_client_video
from modulus.stage1_create_raw_json import create_stage1_json
from modulus.stage2_create_estimate import stage2_create_estimate

DATE = "24-02-2026"

client_name = "Штурм"

PROJECT_TYPE = "ИМ_1"

CLIENT_DIR = f"data/{PROJECT_TYPE}/{client_name}"

safe_client_name = client_name.replace(" ", "_")

# --- пути сохранения ---

OUTPUT_PATH_1 = f"output/1_{safe_client_name}.json"

# --- путь для образцов ---
SAMPLE_JSON_PATH = (
    f"data/{PROJECT_TYPE}/образцы_json/"
    f"{safe_client_name}.json"
)

OUTPUT_PATH_2 = f"output/2_{safe_client_name}.json"

def find_audio_file(client_dir: str):
    """
    Ищет аудио файл в папке клиента
    """
    for file in os.listdir(client_dir):

        if file.lower().endswith((".mp3", ".wav", ".m4a")):
            return os.path.join(client_dir, file)

    return None


def transcription_exists(client_dir: str):
    """
    Проверяет наличие call.txt
    """
    return os.path.exists(
        os.path.join(client_dir, "call.txt")
    )


def save_transcription(client_dir: str, text: str):
    """
    Сохраняет транскрипцию в call.txt
    """
    path = os.path.join(client_dir, "call.txt")

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def save_sample_json(path: str, data: dict):
    """
    Сохраняет sample json
    """

    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Образец сохранён: {path}")


def main():

    transcriber = Transcriber()

    while True:

        # --- 1. Проверяем транскрипцию ---
        if transcription_exists(CLIENT_DIR):

            print("Транскрипция найдена")

            # --- Stage 1 ---
            stage1_data = create_stage1_json(
                client_dir=CLIENT_DIR,
                date=DATE,
                client_name=client_name,
                project_type=PROJECT_TYPE,
                output_path=None  # пока НЕ сохраняем
            )

            print("JSON этапа 1 создан")

            # =====================================================
            # Проверка сметы
            # =====================================================

            if stage1_data.get("estimate") is not None:

                print("Смета найдена")

                os.makedirs(
                    os.path.dirname(SAMPLE_JSON_PATH),
                    exist_ok=True
                )

                with open(
                    SAMPLE_JSON_PATH,
                    "w",
                    encoding="utf-8"
                ) as f:

                    import json

                    json.dump(
                        stage1_data,
                        f,
                        ensure_ascii=False,
                        indent=2
                    )

                print(
                    f"JSON сохранён как образец: "
                    f"{SAMPLE_JSON_PATH}"
                )

                print(
                    "Работа завершена, дальнейшие этапы пропущены"
                )

                return

            # =====================================================
            # Если сметы НЕТ → сохраняем обычный stage1
            # =====================================================

            if OUTPUT_PATH_1:

                os.makedirs(
                    os.path.dirname(OUTPUT_PATH_1),
                    exist_ok=True
                )

                with open(
                    OUTPUT_PATH_1,
                    "w",
                    encoding="utf-8"
                ) as f:

                    import json

                    json.dump(
                        stage1_data,
                        f,
                        ensure_ascii=False,
                        indent=2
                    )

                print(f"Stage1 сохранён: {OUTPUT_PATH_1}")

            break

        # --- 2. Ищем аудио ---
        audio_path = find_audio_file(CLIENT_DIR)

        if audio_path:

            print("Найдено аудио, отправляем на транскрипцию")

            result = transcriber.transcribe(audio_path)

            text = result.get("text", "")

            save_transcription(CLIENT_DIR, text)

            print("Транскрипция создана, повторяем цикл")

            continue

        # --- 3. Ищем видео ---
        print("Аудио не найдено, ищем видео")

        audio_path = process_client_video(CLIENT_DIR)

        if audio_path:

            print("Видео конвертировано в аудио, повторяем цикл")

            continue

        # --- 4. Ошибка ---
        raise Exception(
            "Нет данных: отсутствуют транскрипция, аудио и видео"
        )

    # =====================================================
    # Stage 2 — генерация estimate
    # =====================================================

    examples = []

    examples_dir = f"data/{PROJECT_TYPE}/образцы_json"

    if os.path.exists(examples_dir):

        for file in os.listdir(examples_dir):

            if file.endswith(".json"):

                path = os.path.join(
                    examples_dir,
                    file
                )

                with open(
                    path,
                    "r",
                    encoding="utf-8"
                ) as f:

                    examples.append(
                        json.load(f)
                    )

    estimate_result = stage2_create_estimate(
        raw_stage1_data=stage1_data,
        examples=examples,
        directory_path="Справочник/Справочник.json",
        output_path=OUTPUT_PATH_2
    )

    if estimate_result.get("error"):

        print("Stage2 завершился с ошибкой")

        return

    print("Estimate создан")

# estimate_to_xlsx(
#     data=estimate_result,
#     output_csv_path=f"output/CSV_{safe_client_name}.csv",
#     output_xlsx_path=f"output/XLSX_{safe_client_name}.xlsx"
# )


if __name__ == "__main__":
    main()