from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd

SUPPORTED_EXTENSIONS = ["csv", "xlsx", "xls", "parquet", "json"]


def list_excel_sheets(file_bytes: bytes) -> list[str]:
    """Retourne la liste des feuilles d'un classeur Excel (.xlsx / .xls)."""
    with pd.ExcelFile(BytesIO(file_bytes)) as excel_file:
        return list(excel_file.sheet_names)


def load_uploaded_dataset(
    uploaded_file: Any,
    sheet_name: str | int | None = 0,
    csv_sep: str = ",",
) -> pd.DataFrame:
    """Charge un fichier importé (CSV, Excel, Parquet, JSON) en DataFrame."""
    filename = getattr(uploaded_file, "name", "")
    if not filename:
        raise ValueError("Nom de fichier manquant.")

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Format '.{ext}' non supporté. Formats acceptés : {', '.join(SUPPORTED_EXTENSIONS)}."
        )

    raw_bytes = (
        uploaded_file.getvalue()
        if hasattr(uploaded_file, "getvalue")
        else uploaded_file.read()
    )
    if not raw_bytes:
        raise ValueError("Le fichier importé est vide.")

    buffer = BytesIO(raw_bytes)

    if ext == "csv":
        df = pd.read_csv(buffer, sep=csv_sep)
    elif ext in {"xlsx", "xls"}:
        df = pd.read_excel(buffer, sheet_name=0 if sheet_name is None else sheet_name)
    elif ext == "parquet":
        df = pd.read_parquet(buffer)
    elif ext == "json":
        df = pd.read_json(buffer)
    else:
        raise ValueError(f"Format non géré : {ext}")

    if isinstance(df, dict):
        first_key = next(iter(df))
        df = df[first_key]

    df = df.copy()
    df.columns = [str(col).strip().lower() for col in df.columns]
    return df
