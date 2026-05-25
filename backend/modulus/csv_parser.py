import csv


HEADERS = [
    "Наименование работ",
    "Исполнитель",
    "Ставка, руб./час",
    "Время, ч.",
    "Сумма, руб."
]


def parse_csv_to_json(file_path: str, delimiter: str = ","):

    result = []

    with open(file_path, mode="r", encoding="utf-8") as file:

        lines = file.readlines()

    header_index = None

    # ищем строку заголовков
    for i, line in enumerate(lines):

        row = next(csv.reader([line], delimiter=delimiter))

        cleaned = [x.strip() for x in row]

        if cleaned == HEADERS:

            header_index = i
            break

    if header_index is None:
        raise Exception("Не найден заголовок таблицы")

    # =====================================================
    # строки ДО заголовка
    # =====================================================

    for line in lines[:header_index]:

        row = next(csv.reader([line], delimiter=delimiter))

        row = [x.strip() for x in row]

        result.append({
            "raw": row
        })

    # =====================================================
    # таблица ПОСЛЕ заголовка
    # =====================================================

    csv_content = lines[header_index:]

    reader = csv.DictReader(
        csv_content,
        delimiter=delimiter
    )

    for row in reader:

        clean_row = {}

        for key, value in row.items():

            if key is None:
                continue

            key = key.strip()

            if value:
                value = value.strip()

            clean_row[key] = value

        result.append(clean_row)

    return result