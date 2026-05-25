import os
import csv
from openpyxl import Workbook
from openpyxl.utils import get_column_letter


def estimate_to_xlsx(
    data: dict,
    output_csv_path: str = None,
    output_xlsx_path: str = None
):
    """
    Конвертирует поле estimate из JSON:
    -> CSV
    -> XLSX

    Ожидает:

    {
        "estimate": [...]
    }

    Если estimate отсутствует или пустой:
    -> создаётся пустая таблица
    """

    estimate = data.get("estimate")

    if estimate is None:
        estimate = []

    # =====================================================
    # Определяем поля
    # =====================================================

    headers = set()

    for item in estimate:

        if isinstance(item, dict):

            for key in item.keys():
                headers.add(key)

    headers = list(headers)

    # =====================================================
    # CSV
    # =====================================================

    if output_csv_path:

        os.makedirs(
            os.path.dirname(output_csv_path),
            exist_ok=True
        )

        with open(
            output_csv_path,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as csvfile:

            writer = csv.DictWriter(
                csvfile,
                fieldnames=headers
            )

            writer.writeheader()

            for row in estimate:

                if isinstance(row, dict):
                    writer.writerow(row)

        print(f"✅ CSV сохранён: {output_csv_path}")

    # =====================================================
    # XLSX
    # =====================================================

    if output_xlsx_path:

        os.makedirs(
            os.path.dirname(output_xlsx_path),
            exist_ok=True
        )

        wb = Workbook()

        ws = wb.active

        ws.title = "Estimate"

        # --- заголовки ---
        for col_index, header in enumerate(headers, start=1):

            ws.cell(
                row=1,
                column=col_index,
                value=header
            )

        # --- строки ---
        for row_index, row_data in enumerate(
            estimate,
            start=2
        ):

            if not isinstance(row_data, dict):
                continue

            for col_index, header in enumerate(
                headers,
                start=1
            ):

                value = row_data.get(header)

                ws.cell(
                    row=row_index,
                    column=col_index,
                    value=value
                )

        # =================================================
        # Автоширина колонок
        # =================================================

        for column_cells in ws.columns:

            max_length = 0

            column = column_cells[0].column

            for cell in column_cells:

                try:

                    if cell.value:

                        max_length = max(
                            max_length,
                            len(str(cell.value))
                        )

                except:
                    pass

            adjusted_width = max_length + 4

            ws.column_dimensions[
                get_column_letter(column)
            ].width = adjusted_width

        wb.save(output_xlsx_path)

        print(f"✅ XLSX сохранён: {output_xlsx_path}")