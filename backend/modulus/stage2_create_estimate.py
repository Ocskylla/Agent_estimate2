import json
import os
import re
from backend.modulus.llm import LLM

llm = LLM()


def parse_number(value: str) -> int:
    """
    Преобразует:
    '3 000' -> 3000
    """

    if not value:
        return 0

    value = str(value)

    value = value.replace(" ", "")
    value = value.replace("\u00A0", "")

    digits = re.findall(r"\d+", value)

    if not digits:
        return 0

    return int("".join(digits))


def format_number(value: int) -> str:
    """
    12000 -> '12 000'
    """

    return f"{value:,}".replace(",", " ")


def load_directory(directory_path: str) -> dict:
    """
    Загружает справочник исполнителей.

    Возвращает:
    {
        "Дизайнер": "3000",
        ...
    }
    """

    with open(directory_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    result = {}

    for item in data:

        executor = item.get("Исполнитель", "").strip()
        rate = item.get("Ставка, руб./час", "").strip()

        if executor and rate:
            result[executor] = rate

    return result


def extract_json(text: str) -> str:

    text = text.strip()

    text = re.sub(
        r"```json",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = text.replace("```", "")
    text = text.strip()

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        return text

    return text[start:end + 1]


def add_rates_and_sums(
    estimate: list,
    directory: dict
) -> list:
    """
    Добавляет:
    - Ставка, руб./час
    - Сумма, руб.
    - Стоимость этапа
    - Итого по проекту
    """

    result = []

    stage_hours = 0
    stage_sum = 0

    total_hours = 0
    total_sum = 0

    final_empty_found = False

    for index, item in enumerate(estimate):

        # первые raw блоки
        if "raw" in item:
            result.append(item)
            continue

        work_name = item.get(
            "Наименование работ",
            ""
        ).strip()

        executor = item.get(
            "Исполнитель",
            ""
        ).strip()

        hours = item.get(
            "Время, ч.",
            ""
        ).strip()

        # =========================================
        # ДОБАВЛЯЕМ СТАВКУ
        # =========================================

        rate = ""

        if executor:

            executors = [
                x.strip()
                for x in executor.replace(
                    "\r",
                    ""
                ).replace(
                    "\n",
                    ""
                ).split("/")
                if x.strip()
            ]

            found_rates = []

            for ex in executors:

                if ex in directory:
                    found_rates.append(
                        directory[ex]
                    )

            if found_rates:
                rate = found_rates[0]

        item["Ставка, руб./час"] = rate

        # =========================================
        # СЧИТАЕМ СУММУ
        # =========================================

        item_sum = ""

        is_training = (
            "обучение" in work_name.lower()
        )

        if is_training:

            item_sum = "Бесплатно"

        else:

            if rate and hours:

                rate_num = parse_number(rate)
                hours_num = parse_number(hours)

                total = rate_num * hours_num

                item_sum = format_number(total)

        item["Сумма, руб."] = item_sum

        # =========================================
        # ФИНАЛЬНЫЙ ПУСТОЙ ОБЪЕКТ
        # =========================================

        is_final_empty = (
            work_name == ""
            and executor == ""
            and hours == ""
        )

        # =========================================
        # ЕСЛИ НАЧАЛСЯ НОВЫЙ ЭТАП
        # =========================================

        is_stage_header = (
            work_name != ""
            and executor == ""
            and hours == ""
        )

        if (
            is_stage_header
            and stage_hours > 0
        ):

            stage_item = {
                "Наименование работ": "Стоимость этапа",
                "Исполнитель": "",
                "Ставка, руб./час": "",
                "Время, ч.": str(stage_hours),
                "Сумма, руб.": format_number(stage_sum)
            }

            result.append(stage_item)

            total_hours += stage_hours
            total_sum += stage_sum

            stage_hours = 0
            stage_sum = 0

        # =========================================
        # ДОБАВЛЯЕМ ТЕКУЩИЙ ОБЪЕКТ
        # =========================================

        result.append(item)

        # =========================================
        # ЕСЛИ ЭТО НЕ ЗАГОЛОВОК ЭТАПА
        # =========================================

        if not is_stage_header and not is_final_empty:

            hours_num = parse_number(hours)

            stage_hours += hours_num

            if item_sum != "Бесплатно":
                stage_sum += parse_number(
                    item_sum
                )

        # =========================================
        # ЕСЛИ ФИНАЛЬНЫЙ ПУСТОЙ
        # =========================================

        if is_final_empty:

            if stage_hours > 0:

                stage_item = {
                    "Наименование работ": "Стоимость этапа",
                    "Исполнитель": "",
                    "Ставка, руб./час": "",
                    "Время, ч.": str(stage_hours),
                    "Сумма, руб.": format_number(stage_sum)
                }

                result.insert(
                    len(result) - 1,
                    stage_item
                )

                total_hours += stage_hours
                total_sum += stage_sum

            final_empty_found = True

    # =========================================
    # ИТОГО ПО ПРОЕКТУ
    # =========================================

    if final_empty_found:

        result.append({
            "Наименование работ": "Итого по проекту",
            "Исполнитель": "",
            "Ставка, руб./час": "",
            "Время, ч.": str(total_hours),
            "Сумма, руб.": format_number(total_sum)
        })

    return result


def stage2_create_estimate(
    raw_stage1_data: dict,
    examples: list,
    directory_path: str,
    output_path: str = None
) -> dict:

    # =========================================
    # ПРИМЕРЫ
    # =========================================

    examples_text = ""

    for index, example in enumerate(
        examples[:2], # Срез примеров
        start=1
    ):

        examples_text += f"""

================ EXAMPLE {index} ================

{json.dumps(example, ensure_ascii=False, indent=2)}

"""

    # =========================================
    # СПРАВОЧНИК
    # =========================================

    directory_data = load_directory(
        directory_path
    )

    directory_text = json.dumps(
        [
            {
                "Исполнитель": k,
                "Ставка, руб./час": v
            }
            for k, v in directory_data.items()
        ],
        ensure_ascii=False,
        indent=2
    )

    # =========================================
    # PROMPT
    # =========================================

    prompt = f"""
Ты senior бизнес-аналитик digital/web студии.

Тебе передаются:

1. Примеры старых проектов
2. Справочник исполнителей
3. Новый сырой проект

==================================================
ВАЖНО ПРО ПРИМЕРЫ
==================================================

Примеры нужны ТОЛЬКО чтобы понять:

- как формируются этапы
- как выделяются работы
- как из сырого текста появляются работы
- как выбираются исполнители
- как оцениваются часы

НЕЛЬЗЯ:

- копировать этапы
- копировать работы
- копировать структуру проекта
- копировать текст
- копировать scope

Все работы должны создаваться
ТОЛЬКО на основе нового проекта.

==================================================
ГЛАВНЫЙ ИСТОЧНИК
==================================================

Главный источник данных:
НОВЫЙ ПРОЕКТ.

==================================================
ПРИОРИТЕТ ПОЛЕЙ
==================================================

Используй данные проекта
СТРОГО в таком приоритете:

1. transcription
2. additional_request
3. primary_request
4. остальные поля проекта

==================================================
КАК ИСПОЛЬЗОВАТЬ ПОЛЯ
==================================================

transcription:
- главный источник деталей проекта
- главный источник функциональности
- главный источник бизнес-логики
- главный источник этапов
- главный источник работ

Если информация есть в transcription —
она важнее всех остальных полей.

==================================================

additional_request:
- используется как дополнение
- используется для уточнений
- используется для дополнительных работ

==================================================

primary_request:
- используется как общий overview проекта
- используется если информации нет
в transcription

==================================================

Остальные поля:
- вспомогательные
- используются только если информации
нет в основных полях

==================================================
ВАЖНО
==================================================

Если transcription противоречит:
- primary_request
или
- additional_request

то приоритет всегда у transcription.

Работы, этапы и функциональность
нужно извлекать прежде всего
из transcription.

==================================================
ЭТАПЫ
==================================================

Этап — это объект:

{{
  "Наименование работ": "Название этапа",
  "Исполнитель": "",
  "Время, ч.": ""
}}

Этапы:
- должны быть логичными
- должны быть уникальными
- должны соответствовать проекту

==================================================
ИСПОЛНИТЕЛИ
==================================================

Используй ТОЛЬКО исполнителей
из справочника.

Если подходящего исполнителя нет:
оставляй пустую строку.

Не придумывай новые роли.

==================================================
ЧАСЫ
==================================================

Поле:
"Время, ч."

Должно содержать:
- минимально достаточную оценку
- реалистичное время

Не копируй часы из примеров.

==================================================
ОБУЧЕНИЕ
==================================================

Во всей estimate
должен быть РОВНО ОДИН объект,
в котором есть слово:

"Обучение"
или
"обучение"

Это слово должно встретиться
ТОЛЬКО 1 раз.

==================================================
ФИНАЛЬНЫЙ ОБЪЕКТ
==================================================

Последний объект estimate ОБЯЗАТЕЛЬНО:

{{
  "Наименование работ": "",
  "Исполнитель": "",
  "Время, ч.": ""
}}

Он:
- один
- только в конце

==================================================
ПЕРВЫЕ ДВА ОБЪЕКТА
==================================================

Первые два объекта estimate:

{{
  "raw": [...]
}}


==================================================
СПРАВОЧНИК
==================================================

{directory_text}

==================================================
ПРИМЕРЫ
==================================================

{examples_text}

==================================================
НОВЫЙ ПРОЕКТ
==================================================

{json.dumps(raw_stage1_data, ensure_ascii=False, indent=2)}

==================================================
ЧТО ВЕРНУТЬ
==================================================

Верни ТОЛЬКО JSON:

{{
  "estimate": [...]
}}

Без markdown.
Без пояснений.
Без текста.
"""

    raw_response = llm.chat(prompt)

    raw_response = raw_response.strip()

    raw_response = extract_json(
        raw_response
    )

    if not raw_response.strip():

        return {
            "error": "empty_response",
            "raw": raw_response
        }

    try:

        result = json.loads(raw_response)

    except Exception as e:

        print("❌ JSON parse error")
        print(e)

        return {
            "error": "invalid_json",
            "raw": raw_response
        }

    estimate = result.get(
        "estimate",
        []
    )

    # =========================================
    # ЧИСТИМ ЛИШНИЕ ОБЪЕКТЫ ОТ LLM
    # ДО add_rates_and_sums
    # =========================================

    cleaned_estimate = []

    final_empty_found = False

    banned_prefixes = [
        "Стоимость этапа",
        "Итого",
        "Смета проекта",
        "Срок разработки",
        "Гарантийный срок"
    ]

    for item in estimate:

        if "raw" in item:
            cleaned_estimate.append(item)
            continue

        work_name = item.get(
            "Наименование работ",
            ""
        ).strip()

        # --------------------------------
        # если уже был финальный пустой
        # дальше ничего не берём
        # --------------------------------

        if final_empty_found:
            continue

        # --------------------------------
        # финальный пустой объект
        # --------------------------------

        is_final_empty = (
            item.get("Наименование работ", "").strip() == ""
            and item.get("Исполнитель", "").strip() == ""
            and item.get("Время, ч.", "").strip() == ""
        )

        if is_final_empty:

            cleaned_estimate.append({
                "Наименование работ": "",
                "Исполнитель": "",
                "Время, ч.": "",
                "Ставка, руб./час": "",
                "Сумма, руб.": ""
            })

            final_empty_found = True

            continue

        # --------------------------------
        # удаляем мусор от LLM
        # --------------------------------

        banned = False

        for prefix in banned_prefixes:

            if work_name.startswith(prefix):
                banned = True
                break

        if banned:
            continue

        cleaned_estimate.append(item)

    estimate = cleaned_estimate


    # =========================================
    # ДОБАВЛЯЕМ СТАВКИ И СУММЫ
    # =========================================

    estimate = add_rates_and_sums(
        estimate,
        directory_data
    )

    # =========================================
    # ФИНАЛЬНЫЙ RESULT
    # =========================================

    full_result = dict(raw_stage1_data)

    full_result["estimate"] = estimate

    # =========================================
    # СОХРАНЕНИЕ
    # =========================================

    if output_path:

        os.makedirs(
            os.path.dirname(output_path),
            exist_ok=True
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                full_result,
                f,
                ensure_ascii=False,
                indent=2
            )

        print(
            f"✅ Stage2 сохранён: {output_path}"
        )

    return full_result