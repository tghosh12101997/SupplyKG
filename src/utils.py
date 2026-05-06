import re
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd


def clean_column_name(col: str) -> str:
    col = str(col).strip().lower()
    col = re.sub(r"[^a-z0-9]+", "_", col)
    return col.strip("_")


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [clean_column_name(c) for c in df.columns]
    return df


def find_first_existing_file(folder: Path, extensions=(".csv", ".xlsx", ".xls")) -> Path:
    files = []
    for ext in extensions:
        files.extend(folder.rglob(f"*{ext}"))
    if not files:
        raise FileNotFoundError(
            f"No dataset file found in {folder}. Put your Kaggle CSV/XLSX file there first."
        )
    return sorted(files)[0]


def read_table(path: Path, nrows: Optional[int] = None) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        try:
            return pd.read_csv(path, encoding="utf-8", nrows=nrows)
        except UnicodeDecodeError:
            return pd.read_csv(path, encoding="latin1", nrows=nrows)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path, nrows=nrows)
    raise ValueError(f"Unsupported file type: {path}")


def choose_column(df: pd.DataFrame, candidates: Iterable[str]) -> Optional[str]:
    cols = list(df.columns)
    normalized_candidates = [clean_column_name(c) for c in candidates]
    for candidate in normalized_candidates:
        if candidate in cols:
            return candidate
    for candidate in normalized_candidates:
        for col in cols:
            if candidate in col or col in candidate:
                return col
    return None


def safe_text(value, default="unknown") -> str:
    if pd.isna(value):
        return default
    text = str(value).strip()
    return text if text else default


def slugify(value) -> str:
    text = safe_text(value)
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_") or "unknown"


def cap_rows(df: pd.DataFrame, max_rows: int) -> pd.DataFrame:
    if len(df) > max_rows:
        return df.sample(max_rows, random_state=42).reset_index(drop=True)
    return df.reset_index(drop=True)
