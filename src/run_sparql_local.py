import argparse
from pathlib import Path
from rdflib import Graph
from config import RDF_DIR, PROJECT_ROOT


def main(query_file: str):
    g = Graph()
    g.parse(RDF_DIR / "supplykg.ttl", format="turtle")
    q = Path(query_file).read_text(encoding="utf-8")
    for row in g.query(q):
        print(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("query_file", help="Path to .rq query file")
    args = parser.parse_args()
    main(args.query_file)
