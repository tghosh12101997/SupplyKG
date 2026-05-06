from pyshacl import validate
from config import RDF_DIR, ONTOLOGY_DIR


def main():
    data_graph = RDF_DIR / "supplykg.ttl"
    shapes_graph = ONTOLOGY_DIR / "shacl_shapes.ttl"
    conforms, report_graph, report_text = validate(
        data_graph=str(data_graph),
        shacl_graph=str(shapes_graph),
        inference="rdfs",
        serialize_report_graph=True,
    )
    report_path = RDF_DIR / "shacl_report.ttl"
    report_path.write_text(report_graph.decode("utf-8") if isinstance(report_graph, bytes) else str(report_graph), encoding="utf-8")
    print(report_text)
    print(f"Conforms: {conforms}")
    print(f"Saved validation report: {report_path}")


if __name__ == "__main__":
    main()
