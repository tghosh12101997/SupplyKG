"""Transform processed CSV tables into an RDF knowledge graph."""

import pandas as pd
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, PROV, RDF, RDFS, XSD

from config import BASE_URI, PROCESSED_DIR, RDF_DIR
from utils import safe_text, slugify

SKG = Namespace(BASE_URI)
DCAT = Namespace("http://www.w3.org/ns/dcat#")


def uri(local_id: str) -> URIRef:
    return URIRef(BASE_URI + safe_text(local_id).replace(" ", "_"))


def add_literal(g: Graph, subject: URIRef, predicate: URIRef, value, datatype=None) -> None:
    if pd.isna(value):
        return
    text = str(value).strip()
    if not text:
        return
    if datatype in {XSD.decimal, XSD.integer}:
        try:
            text = str(float(value)) if datatype == XSD.decimal else str(int(float(value)))
        except Exception:
            return
    g.add((subject, predicate, Literal(text, datatype=datatype)))


def _load_processed_tables() -> dict[str, pd.DataFrame]:
    files = {
        "countries": PROCESSED_DIR / "countries.csv",
        "suppliers": PROCESSED_DIR / "suppliers.csv",
        "warehouses": PROCESSED_DIR / "warehouses.csv",
        "products": PROCESSED_DIR / "products.csv",
        "shipments": PROCESSED_DIR / "shipments.csv",
        "events": PROCESSED_DIR / "disruption_events.csv",
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Run ingestion scripts first. Missing: " + ", ".join(missing))
    return {name: pd.read_csv(path) for name, path in files.items()}


def build_graph() -> Graph:
    """Build and return the integrated SupplyKG RDF graph."""
    tables = _load_processed_tables()
    countries = tables["countries"]
    suppliers = tables["suppliers"]
    warehouses = tables["warehouses"]
    products = tables["products"]
    shipments = tables["shipments"]
    events = tables["events"]

    g = Graph()
    g.bind("supplykg", SKG)
    g.bind("dcterms", DCTERMS)
    g.bind("prov", PROV)
    g.bind("dcat", DCAT)
    g.bind("rdfs", RDFS)

    for _, row in countries.iterrows():
        country = uri(row["country_id"])
        region = uri(f"region_{slugify(row.get('region_label', row['country_label']))}")
        g.add((country, RDF.type, SKG.Country))
        add_literal(g, country, RDFS.label, row["country_label"])
        g.add((region, RDF.type, SKG.Region))
        add_literal(g, region, RDFS.label, row.get("region_label", row["country_label"]))
        g.add((country, SKG.partOfRegion, region))

    for _, row in suppliers.iterrows():
        supplier = uri(row["supplier_id"])
        country = uri(row["country_id"])
        region = uri(f"region_{slugify(row.get('region_label', row.get('country_label', 'unknown_region')))}")
        g.add((supplier, RDF.type, SKG.Supplier))
        add_literal(g, supplier, RDFS.label, row["supplier_label"])
        add_literal(g, supplier, SKG.shipmentCount, row.get("shipment_count", 0), XSD.integer)
        add_literal(g, supplier, SKG.lateDeliveryRisk, row.get("late_delivery_risk", 0), XSD.decimal)
        add_literal(g, supplier, SKG.totalSalesUSD, row.get("total_sales_usd", 0), XSD.decimal)
        g.add((supplier, SKG.locatedIn, country))
        g.add((supplier, SKG.operatesInRegion, region))

    for _, row in warehouses.iterrows():
        warehouse = uri(row["warehouse_id"])
        g.add((warehouse, RDF.type, SKG.Warehouse))
        add_literal(g, warehouse, RDFS.label, row["warehouse_label"])
        add_literal(g, warehouse, SKG.city, row["city"])
        g.add((warehouse, SKG.locatedIn, uri(row["country_id"])))

    for _, row in products.iterrows():
        product = uri(row["product_id"])
        g.add((product, RDF.type, SKG.Product))
        add_literal(g, product, RDFS.label, row["product_label"])
        add_literal(g, product, SKG.category, row["category"])

    for _, row in shipments.iterrows():
        shipment = uri(row["shipment_id"])
        supplier = uri(row["supplier_id"])
        warehouse = uri(row["warehouse_id"])
        product = uri(row["product_id"])
        g.add((shipment, RDF.type, SKG.Shipment))
        add_literal(g, shipment, SKG.orderReference, row["order_ref"])
        add_literal(g, shipment, SKG.deliveryStatus, row["delivery_status"])
        add_literal(g, shipment, SKG.shippingMode, row["shipping_mode"])
        add_literal(g, shipment, SKG.lateDeliveryRisk, row["late_delivery_risk"], XSD.integer)
        add_literal(g, shipment, SKG.salesUSD, row.get("sales_usd", 0), XSD.decimal)
        add_literal(g, shipment, SKG.quantity, row.get("quantity", 0), XSD.integer)
        add_literal(g, shipment, SKG.orderDate, row.get("order_date", ""))
        add_literal(g, shipment, SKG.shippingDate, row.get("shipping_date", ""))
        add_literal(g, shipment, PROV.wasDerivedFrom, row["source_dataset"])
        g.add((shipment, SKG.startsFrom, supplier))
        g.add((shipment, SKG.endsAt, warehouse))
        g.add((shipment, SKG.transports, product))
        g.add((supplier, SKG.supplierFor, product))

    # Disruption regions do not match DataCo order regions exactly. We keep them as
    # a separate region layer and link suppliers where textual region names match.
    for _, row in events.iterrows():
        event = uri(row["event_id"])
        region = uri(row["region_id"])
        g.add((event, RDF.type, SKG.DisruptionEvent))
        g.add((region, RDF.type, SKG.Region))
        add_literal(g, event, RDFS.label, row["event_label"])
        add_literal(g, event, SKG.sourceEventId, row["source_event_id"])
        add_literal(g, event, SKG.eventType, row["event_type"])
        add_literal(g, event, SKG.industry, row["industry"])
        add_literal(g, event, SKG.supplierTier, row["supplier_tier"], XSD.integer)
        add_literal(g, event, SKG.supplierSize, row["supplier_size"])
        add_literal(g, event, SKG.hasBackupSupplier, row["has_backup_supplier"])
        add_literal(g, event, SKG.severity, row["severity"], XSD.integer)
        add_literal(g, event, SKG.productionImpactPct, row["production_impact_pct"], XSD.decimal)
        add_literal(g, event, SKG.revenueLossUSD, row["revenue_loss_usd"], XSD.decimal)
        add_literal(g, event, SKG.responseType, row["response_type"])
        add_literal(g, event, SKG.responseTimeDays, row["response_time_days"], XSD.integer)
        add_literal(g, event, SKG.partialRecoveryDays, row["partial_recovery_days"], XSD.integer)
        add_literal(g, event, SKG.fullRecoveryDays, row["full_recovery_days"], XSD.integer)
        add_literal(g, event, SKG.permanentSupplierChange, row["permanent_supplier_change"])
        add_literal(g, event, PROV.wasDerivedFrom, row["source_dataset"])
        add_literal(g, region, RDFS.label, row["region_label"])
        g.add((event, SKG.occurredInRegion, region))

    # Exposure links are limited to avoid producing an unnecessarily huge graph.
    events_by_region = events.groupby("region_label", dropna=False).head(25)
    for _, srow in suppliers.iterrows():
        supplier_region = safe_text(srow.get("region_label", ""))
        if not supplier_region:
            continue
        # Direct text match where possible.
        matched = events_by_region[events_by_region["region_label"].str.lower() == supplier_region.lower()]
        for _, erow in matched.iterrows():
            g.add((uri(srow["supplier_id"]), SKG.exposedTo, uri(erow["event_id"])))

    return g


if __name__ == "__main__":
    RDF_DIR.mkdir(parents=True, exist_ok=True)
    graph = build_graph()
    ttl_path = RDF_DIR / "supplykg.ttl"
    jsonld_path = RDF_DIR / "supplykg.jsonld"
    graph.serialize(ttl_path, format="turtle")
    graph.serialize(jsonld_path, format="json-ld", indent=2)
    print(f"Saved {ttl_path}")
    print(f"Saved {jsonld_path}")
    print(f"Triples: {len(graph)}")
