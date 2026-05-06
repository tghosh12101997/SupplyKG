"""Create a normalized disruption-event table from the Kaggle disruption dataset."""

import argparse
import pandas as pd

from config import RAW_DIR, PROCESSED_DIR
from utils import (
    cap_rows,
    choose_column,
    find_first_existing_file,
    normalize_columns,
    read_table,
    safe_text,
    slugify,
)


def _as_int(value, default=0) -> int:
    try:
        return int(float(value))
    except Exception:
        return default


def _as_float(value, default=0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except Exception:
        return default


def build_event_table(max_rows: int = 5000) -> None:
    """Read raw disruption data and write a normalized disruption_events.csv."""
    source_file = find_first_existing_file(RAW_DIR / "disruptions")
    df = normalize_columns(read_table(source_file))
    df = cap_rows(df, max_rows)

    event_id_col = choose_column(df, ["disruption_id", "event_id"])
    region_col = choose_column(df, ["supplier_region", "region", "disruption_region"])
    event_type_col = choose_column(df, ["disruption_type", "event_type", "risk_type"])
    severity_col = choose_column(df, ["disruption_severity", "severity", "risk_score"])
    industry_col = choose_column(df, ["industry", "sector"])
    supplier_tier_col = choose_column(df, ["supplier_tier"])
    supplier_size_col = choose_column(df, ["supplier_size"])
    backup_col = choose_column(df, ["has_backup_supplier"])
    impact_col = choose_column(df, ["production_impact_pct"])
    revenue_loss_col = choose_column(df, ["revenue_loss_usd"])
    response_type_col = choose_column(df, ["response_type"])
    response_time_col = choose_column(df, ["response_time_days"])
    partial_recovery_col = choose_column(df, ["partial_recovery_days"])
    full_recovery_col = choose_column(df, ["full_recovery_days"])
    permanent_change_col = choose_column(df, ["permanent_supplier_change"])

    required = {
        "supplier_region": region_col,
        "disruption_type": event_type_col,
        "disruption_severity": severity_col,
        "industry": industry_col,
    }
    missing = [name for name, col in required.items() if col is None]
    if missing:
        raise ValueError(f"Missing required columns after normalization: {missing}")

    events = []
    for idx, row in df.iterrows():
        source_event_id = safe_text(row[event_id_col], f"DIS-{idx:06d}") if event_id_col else f"DIS-{idx:06d}"
        region_value = safe_text(row[region_col], "unknown_region")
        event_type = safe_text(row[event_type_col], "disruption")
        severity = _as_int(row[severity_col], 0)
        industry = safe_text(row[industry_col], "general")
        full_recovery_days = _as_int(row[full_recovery_col], 0) if full_recovery_col else 0
        production_impact_pct = _as_float(row[impact_col], 0.0) if impact_col else 0.0
        revenue_loss_usd = _as_float(row[revenue_loss_col], 0.0) if revenue_loss_col else 0.0

        events.append(
            {
                "event_id": f"event_{slugify(source_event_id)}",
                "source_event_id": source_event_id,
                "event_label": f"{event_type} affecting {industry} in {region_value}",
                "region_id": f"region_{slugify(region_value)}",
                "region_label": region_value,
                "event_type": event_type,
                "industry": industry,
                "supplier_tier": _as_int(row[supplier_tier_col], 0) if supplier_tier_col else 0,
                "supplier_size": safe_text(row[supplier_size_col], "unknown") if supplier_size_col else "unknown",
                "has_backup_supplier": safe_text(row[backup_col], "unknown") if backup_col else "unknown",
                "severity": severity,
                "production_impact_pct": round(production_impact_pct, 2),
                "revenue_loss_usd": round(revenue_loss_usd, 2),
                "response_type": safe_text(row[response_type_col], "unknown") if response_type_col else "unknown",
                "response_time_days": _as_int(row[response_time_col], 0) if response_time_col else 0,
                "partial_recovery_days": _as_int(row[partial_recovery_col], 0) if partial_recovery_col else 0,
                "full_recovery_days": full_recovery_days,
                "permanent_supplier_change": safe_text(row[permanent_change_col], "unknown") if permanent_change_col else "unknown",
                "source_dataset": source_file.name,
            }
        )

    event_df = pd.DataFrame(events)
    event_df.to_csv(PROCESSED_DIR / "disruption_events.csv", index=False)

    print(f"Processed disruption file: {source_file}")
    print(f"Rows exported: {len(event_df)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-rows", type=int, default=5000)
    args = parser.parse_args()
    build_event_table(args.max_rows)
