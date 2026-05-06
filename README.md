# SupplyKG: Semantic Data Management for Security-of-Supply Analysis

**Author:** Tathagata Ghosh  
**Project type:** Linked Data / RDF / SPARQL / DCAT / SHACL portfolio project

SupplyKG is a semantic data management prototype for security-of-supply analysis. It integrates supply-chain records and disruption-event data into an RDF knowledge graph, validates it with SHACL, describes datasets using DCAT metadata, and provides a small Streamlit dashboard for risk exploration.

The current MVP uses two Kaggle datasets:

1. DataCo Smart Supply Chain for Big Data Analysis
2. Supply Chain Disruption and Recovery Dataset

The project is intentionally designed as a small but complete research-data-management prototype. It shows data ingestion, schema harmonisation, RDF transformation, semantic modelling, SHACL validation, DCAT metadata, SPARQL querying, and a basic dashboard.

---

## 1. Architecture

```text
Kaggle CSV files
      ↓
Python ingestion scripts
      ↓
processed CSV tables
      ↓
RDFLib transformation
      ↓
SupplyKG RDF graph
      ↓
SHACL validation + DCAT catalogue
      ↓
SPARQL queries + Streamlit dashboard + Fuseki endpoint
```

---

## 2. Folder structure

```text
SupplyKG/
├── app/
│   └── streamlit_dashboard.py
├── data/
│   ├── raw/
│   │   ├── dataco/
│   │   └── disruptions/
│   ├── processed/
│   └── rdf/
├── ontology/
│   ├── supplykg_ontology.ttl
│   └── shacl_shapes.ttl
├── src/
│   ├── config.py
│   ├── ingest_supply_chain.py
│   ├── ingest_events.py
│   ├── transform_to_rdf.py
│   ├── generate_dcat.py
│   ├── validate_shacl.py
│   ├── run_sparql_local.py
│   └── queries/
├── docker-compose.yml
├── run_pipeline.py
├── requirements.txt
└── README.md
```

---

## 3. Dataset placement

After downloading the two Kaggle datasets, place them like this:

```text
data/raw/dataco/<DataCo CSV file here>
data/raw/disruptions/<Supply Chain Disruption CSV file here>
```

The scripts automatically pick the first CSV or Excel file in each folder.

Recommended file layout:

```text
data/raw/dataco/DataCoSupplyChainDataset.csv
data/raw/disruptions/supply_chain_disruption_and_recovery.csv
```

The raw Kaggle files are ignored by Git through `.gitignore`, because dataset licences and file sizes should be handled separately.

---

## 4. Setup

### Windows PowerShell

```powershell
cd SupplyKG
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### macOS / Linux

```bash
cd SupplyKG
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 5. Run the full pipeline

```bash
python run_pipeline.py
```

This creates:

```text
data/processed/shipments.csv
data/processed/suppliers.csv
data/processed/warehouses.csv
data/processed/products.csv
data/processed/countries.csv
data/processed/disruption_events.csv
data/rdf/supplykg.ttl
data/rdf/supplykg.jsonld
data/rdf/dcat_catalog.ttl
```

---

## 6. Validate the RDF graph with SHACL

```bash
python src/validate_shacl.py
```

Expected output:

```text
Conforms: True
Saved validation report: data/rdf/shacl_report.ttl
```

If the graph does not conform, check the generated report and inspect missing labels, missing country links, or incorrect literal datatypes.

---

## 7. Run local SPARQL queries

```bash
python src/run_sparql_local.py src/queries/high_risk_suppliers.rq
python src/run_sparql_local.py src/queries/late_shipments.rq
```

---

## 8. Run the dashboard

```bash
streamlit run app/streamlit_dashboard.py
```

The dashboard shows:

- number of shipments, suppliers, products, and disruption events
- average late-delivery risk by country
- disruption event counts by country
- shipment and event samples
- a local SPARQL query runner

---

## 9. Optional: run Apache Jena Fuseki

Start Fuseki:

```bash
docker compose up -d
```

Open:

```text
http://localhost:3030
```

Default admin password:

```text
admin
```

The generated RDF graph is available in:

```text
data/rdf/supplykg.ttl
```

You can upload it manually into the `supplykg` dataset through the Fuseki UI.

Stop Fuseki:

```bash
docker compose down
```

---

## 10. Example SPARQL queries

### High-risk exposed suppliers

```sparql
PREFIX supplykg: <https://w3id.org/supplykg/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?supplier ?supplierLabel ?country ?event ?eventType
WHERE {
  ?supplier a supplykg:Supplier ;
            rdfs:label ?supplierLabel ;
            supplykg:locatedIn ?country ;
            supplykg:exposedTo ?event .
  ?event supplykg:eventType ?eventType .
}
LIMIT 50
```

### Late-delivery shipments

```sparql
PREFIX supplykg: <https://w3id.org/supplykg/>

SELECT ?shipment ?risk ?mode ?status
WHERE {
  ?shipment a supplykg:Shipment ;
            supplykg:lateDeliveryRisk ?risk ;
            supplykg:shippingMode ?mode ;
            supplykg:deliveryStatus ?status .
  FILTER(?risk = 1)
}
LIMIT 50
```

### DCAT dataset catalogue

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dcterms: <http://purl.org/dc/terms/>

SELECT ?dataset ?title ?description
WHERE {
  ?catalog a dcat:Catalog ;
           dcat:dataset ?dataset .
  ?dataset dcterms:title ?title ;
           dcterms:description ?description .
}
```

---

## 11. RDF model

Important classes:

```text
supplykg:Supplier
supplykg:Warehouse
supplykg:Shipment
supplykg:Product
supplykg:Country
supplykg:DisruptionEvent
```

Important relationships:

```text
Supplier locatedIn Country
Shipment startsFrom Supplier
Shipment endsAt Warehouse
Shipment transports Product
DisruptionEvent occurredIn Country
Supplier exposedTo DisruptionEvent
```

---

## 12. Current limitations

This MVP uses country-level exposure matching. If a supplier and disruption event share the same country identifier, the supplier is marked as exposed to the event. This is simple and explainable, but it is not yet a full geospatial distance model.

Future improvements:

- add Natural Earth ports and country geometry
- add GeoSPARQL geometries
- add GDELT event data
- add Open Power System Data time-series
- add real route-risk scoring
- deploy Fuseki and Streamlit with Docker
- add a natural-language-to-SPARQL interface

---

## 13. Interview explanation

A concise explanation:

> SupplyKG is a Linked Data prototype for security-of-supply analysis. I integrated supply-chain and disruption-event datasets, harmonised them into processed relational tables, transformed them into RDF using a compact ontology, described the datasets with DCAT metadata, validated the graph with SHACL, and exposed the result through SPARQL queries and a dashboard. The aim was to demonstrate how heterogeneous operational data can become queryable semantic infrastructure.

