from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "src"))

from config import RDF_DIR
from generate_dcat import build_catalog
from ingest_events import build_event_table
from ingest_supply_chain import build_supply_tables
from transform_to_rdf import build_graph


def main(max_rows: int = 3000) -> None:
    build_supply_tables(max_rows=max_rows)
    build_event_table(max_rows=max_rows)
    graph = build_graph()
    RDF_DIR.mkdir(parents=True, exist_ok=True)
    graph.serialize(RDF_DIR / "supplykg.ttl", format="turtle")
    graph.serialize(RDF_DIR / "supplykg.jsonld", format="json-ld", indent=2)
    build_catalog()
    print(f"Pipeline complete. RDF triples: {len(graph)}")
    print("Next: python src/validate_shacl.py")
    print("Next: streamlit run app/streamlit_dashboard.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-rows", type=int, default=3000, help="Rows sampled from each raw dataset")
    args = parser.parse_args()
    main(max_rows=args.max_rows)
