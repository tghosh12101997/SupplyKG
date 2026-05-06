"""Create normalized supply-chain tables from the DataCo Kaggle dataset.

The raw DataCo file contains order-line records. This script reduces it into a
small set of clean, reusable CSV tables that are easier to transform into RDF.
"""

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


def build_supply_tables(max_rows: int = 5000) -> None:
    """Read raw DataCo data and write normalized processed CSV tables."""
    source_file = find_first_existing_file(RAW_DIR / "dataco")
    df = normalize_columns(read_table(source_file))
    df = cap_rows(df, max_rows)

    order_col = choose_column(df, ["order_id", "order_item_id"])
    product_col = choose_column(df, ["product_name", "product_card_id"])
    category_col = choose_column(df, ["category_name", "department_name"])
    country_col = choose_column(df, ["order_country", "customer_country", "market"])
    region_col = choose_column(df, ["order_region", "market"])
    city_col = choose_column(df, ["order_city", "customer_city"])
    status_col = choose_column(df, ["delivery_status", "order_status"])
    ship_mode_col = choose_column(df, ["shipping_mode", "type"])
    late_col = choose_column(df, ["late_delivery_risk"])
    sales_col = choose_column(df, ["sales", "order_item_total", "sales_per_customer"])
    quantity_col = choose_column(df, ["order_item_quantity"])
    order_date_col = choose_column(df, ["order_date_dateorders", "order_date"])
    shipping_date_col = choose_column(df, ["shipping_date_dateorders", "shipping_date"])

    required = {
        "order": order_col,
        "product": product_col,
        "country": country_col,
        "late_delivery_risk": late_col,
    }
    missing = [name for name, col in required.items() if col is None]
    if missing:
        raise ValueError(f"Missing required columns after normalization: {missing}")

    records = []
    suppliers = {}
    warehouses = {}
    products = {}
    countries = {}

    for idx, row in df.iterrows():
        order_value = safe_text(row[order_col], f"order_{idx}")
        product_value = safe_text(row[product_col], f"product_{idx}")
        category_value = safe_text(row[category_col], "general") if category_col else "general"
        country_value = safe_text(row[country_col], "unknown_country")
        region_value = safe_text(row[region_col], country_value) if region_col else country_value
        city_value = safe_text(row[city_col], "unknown_city") if city_col else "unknown_city"
        status_value = safe_text(row[status_col], "unknown") if status_col else "unknown"
        ship_mode_value = safe_text(row[ship_mode_col], "standard") if ship_mode_col else "standard"

        late_risk = _as_int(row[late_col], 0)
        sales_value = _as_float(row[sales_col], 0.0) if sales_col else 0.0
        quantity_value = _as_int(row[quantity_col], 1) if quantity_col else 1
        order_date = safe_text(row[order_date_col], "") if order_date_col else ""
        shipping_date = safe_text(row[shipping_date_col], "") if shipping_date_col else ""

        country_id = f"country_{slugify(country_value)}"
        supplier_id = f"supplier_{slugify(country_value)}_{idx % 60:02d}"
        warehouse_id = f"warehouse_{slugify(city_value)}_{idx % 25:02d}"
        product_id = f"product_{slugify(product_value)}"
        shipment_id = f"shipment_{slugify(order_value)}_{idx}"

        records.append(
            {
                "shipment_id": shipment_id,
                "order_ref": order_value,
                "supplier_id": supplier_id,
                "warehouse_id": warehouse_id,
                "product_id": product_id,
                "product_label": product_value,
                "category": category_value,
                "country_id": country_id,
                "country_label": country_value,
                "region_label": region_value,
                "city": city_value,
                "delivery_status": status_value,
                "shipping_mode": ship_mode_value,
                "late_delivery_risk": late_risk,
                "sales_usd": round(sales_value, 2),
                "quantity": quantity_value,
                "order_date": order_date,
                "shipping_date": shipping_date,
                "source_dataset": source_file.name,
            }
        )

        countries[country_id] = {
            "country_id": country_id,
            "country_label": country_value,
            "region_label": region_value,
        }
        suppliers[supplier_id] = {
            "supplier_id": supplier_id,
            "supplier_label": f"Supplier {idx % 60:02d} - {country_value}",
            "country_id": country_id,
            "country_label": country_value,
            "region_label": region_value,
        }
        warehouses[warehouse_id] = {
            "warehouse_id": warehouse_id,
            "warehouse_label": f"Warehouse {city_value}",
            "country_id": country_id,
            "city": city_value,
        }
        products[product_id] = {
            "product_id": product_id,
            "product_label": product_value,
            "category": category_value,
        }

    shipments = pd.DataFrame(records)
    supplier_df = pd.DataFrame(suppliers.values())

    # Supplier risk is aggregated from outbound shipment performance.
    supplier_risk = (
        shipments.groupby("supplier_id", dropna=False)
        .agg(
            shipment_count=("shipment_id", "count"),
            late_delivery_risk=("late_delivery_risk", "mean"),
            total_sales_usd=("sales_usd", "sum"),
        )
        .reset_index()
    )
    supplier_df = supplier_df.merge(supplier_risk, on="supplier_id", how="left")
    supplier_df["late_delivery_risk"] = supplier_df["late_delivery_risk"].round(3)
    supplier_df["total_sales_usd"] = supplier_df["total_sales_usd"].round(2)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    shipments.to_csv(PROCESSED_DIR / "shipments.csv", index=False)
    supplier_df.to_csv(PROCESSED_DIR / "suppliers.csv", index=False)
    pd.DataFrame(warehouses.values()).to_csv(PROCESSED_DIR / "warehouses.csv", index=False)
    pd.DataFrame(products.values()).to_csv(PROCESSED_DIR / "products.csv", index=False)
    pd.DataFrame(countries.values()).to_csv(PROCESSED_DIR / "countries.csv", index=False)

    print(f"Processed supply-chain file: {source_file}")
    print(f"Rows exported: {len(shipments)}")
    print(f"Suppliers exported: {len(supplier_df)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-rows", type=int, default=5000)
    args = parser.parse_args()
    build_supply_tables(args.max_rows)
