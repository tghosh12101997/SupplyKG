from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
RDF_DIR = DATA_DIR / "rdf"
ONTOLOGY_DIR = PROJECT_ROOT / "ontology"

BASE_URI = "https://w3id.org/supplykg/"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
RDF_DIR.mkdir(parents=True, exist_ok=True)
