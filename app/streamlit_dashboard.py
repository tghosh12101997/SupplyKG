from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import streamlit as st
from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import PROCESSED_DIR, RDF_DIR

st.set_page_config(page_title="SupplyKG", layout="wide")
st.title("SupplyKG: RDF Knowledge Graph for Supply-Chain Risk")
st.caption("Semantic data management prototype by Tathagata Ghosh")


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    path = PROCESSED_DIR / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


@st.cache_resource
def load_graph() -> Graph | None:
    graph_path = RDF_DIR / "supplykg.ttl"
    if not graph_path.exists():
        return None
    graph = Graph()
    graph.parse(graph_path, format="turtle")
    return graph


shipments = load_csv("shipments.csv")
events = load_csv("disruption_events.csv")
suppliers = load_csv("suppliers.csv")
products = load_csv("products.csv")

if shipments.empty or events.empty:
    st.warning("Run `python run_pipeline.py` first. The processed CSV files are missing.")
    st.stop()

graph = load_graph()
triple_count = len(graph) if graph is not None else 0

avg_disruption_severity = round(events["severity"].mean(), 2) if "severity" in events else 0
avg_recovery_days = round(events["full_recovery_days"].mean(), 1) if "full_recovery_days" in events else 0

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Shipments", f"{len(shipments):,}")
col2.metric("Suppliers", f"{len(suppliers):,}")
col3.metric("Products", f"{len(products):,}")
col4.metric("Disruption events", f"{len(events):,}")
col5.metric("RDF triples", f"{triple_count:,}")

col6, col7, col8 = st.columns(3)
col6.metric("Average late-delivery risk", f"{shipments['late_delivery_risk'].mean():.2f}")
col7.metric("Average disruption severity", avg_disruption_severity)
col8.metric("Average full recovery days", avg_recovery_days)


tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Risk dashboard", "Supply records", "Events", "Semantic catalogue", "SPARQL demo"]
)

with tab1:
    st.subheader("Operational risk overview")
    c1, c2 = st.columns(2)

    with c1:
        min_shipments = st.slider("Minimum shipments per country", 10, 500, 100, 10)
        country_risk = (
            shipments.groupby("country_label", dropna=False)
            .agg(
                shipments=("shipment_id", "count"),
                late_delivery_risk=("late_delivery_risk", "mean"),
                total_sales_usd=("sales_usd", "sum"),
            )
            .reset_index()
        )
        country_risk = country_risk[country_risk["shipments"] >= min_shipments]
        country_risk = country_risk.sort_values("late_delivery_risk", ascending=False).head(15)
        fig = px.bar(
            country_risk,
            x="country_label",
            y="late_delivery_risk",
            hover_data=["shipments", "total_sales_usd"],
            title="Average late-delivery risk by country",
        )
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        event_counts = (
            events.groupby("region_label", dropna=False)
            .agg(
                events=("event_id", "count"),
                avg_severity=("severity", "mean"),
                avg_recovery_days=("full_recovery_days", "mean"),
            )
            .reset_index()
            .sort_values("events", ascending=False)
        )
        fig = px.bar(
            event_counts,
            x="region_label",
            y="events",
            hover_data=["avg_severity", "avg_recovery_days"],
            title="Disruption event count by supplier region",
        )
        st.plotly_chart(fig, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        supplier_risk = suppliers.sort_values(
            ["late_delivery_risk", "shipment_count"], ascending=[False, False]
        ).head(15)
        fig = px.bar(
            supplier_risk,
            x="supplier_label",
            y="late_delivery_risk",
            hover_data=["shipment_count", "country_label", "total_sales_usd"],
            title="Top supplier late-delivery risk",
        )
        st.plotly_chart(fig, use_container_width=True)

    with c4:
        event_type_counts = events.groupby("event_type").size().reset_index(name="events")
        event_type_counts = event_type_counts.sort_values("events", ascending=False).head(10)
        fig = px.bar(event_type_counts, x="event_type", y="events", title="Top disruption types")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Shipment records")
    st.dataframe(shipments.head(500), use_container_width=True)

with tab3:
    st.subheader("Disruption events")
    st.dataframe(events.head(500), use_container_width=True)

with tab4:
    st.subheader("Generated semantic assets")
    files = []
    for path in sorted(RDF_DIR.glob("*.ttl")) + sorted(RDF_DIR.glob("*.jsonld")):
        files.append({"file": path.name, "size_kb": round(path.stat().st_size / 1024, 1)})
    st.dataframe(pd.DataFrame(files), use_container_width=True)
    st.markdown(
        """
        This tab confirms that the project is not only a dashboard. The pipeline creates RDF Turtle,
        JSON-LD, and DCAT catalogue files that can be loaded into a SPARQL endpoint such as Apache Jena Fuseki.
        """
    )

with tab5:
    st.subheader("Local SPARQL query over `data/rdf/supplykg.ttl`")
    default_query = """
PREFIX supplykg: <https://w3id.org/supplykg/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?supplierLabel ?risk ?shipments ?countryLabel
WHERE {
  ?supplier a supplykg:Supplier ;
            rdfs:label ?supplierLabel ;
            supplykg:lateDeliveryRisk ?risk ;
            supplykg:shipmentCount ?shipments ;
            supplykg:locatedIn ?country .
  ?country rdfs:label ?countryLabel .
  FILTER(?risk >= 0.75 && ?shipments >= 1)
}
LIMIT 25
"""
    query = st.text_area("SPARQL", default_query, height=300)
    if st.button("Run query"):
        if graph is None:
            st.error("RDF graph not found. Run `python run_pipeline.py` first.")
        else:
            try:
                result = graph.query(query)
                rows = list(result)
                columns = [str(v) for v in result.vars]
                st.write(f"Rows: {len(rows)}")
                st.dataframe(
                    pd.DataFrame([tuple(str(x) for x in row) for row in rows], columns=columns),
                    use_container_width=True,
                )
            except Exception as exc:
                st.error(f"SPARQL query failed: {exc}")
