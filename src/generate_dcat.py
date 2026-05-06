from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, DCTERMS, XSD
from datetime import date

from config import BASE_URI, RDF_DIR

DCAT = Namespace("http://www.w3.org/ns/dcat#")
FOAF = Namespace("http://xmlns.com/foaf/0.1/")


def build_catalog():
    g = Graph()
    g.bind("dcat", DCAT)
    g.bind("dcterms", DCTERMS)
    g.bind("foaf", FOAF)

    catalog = URIRef(BASE_URI + "catalog/supplykg")
    author = URIRef(BASE_URI + "agent/tathagata_ghosh")

    g.add((author, RDF.type, FOAF.Person))
    g.add((author, FOAF.name, Literal("Tathagata Ghosh")))

    g.add((catalog, RDF.type, DCAT.Catalog))
    g.add((catalog, DCTERMS.title, Literal("SupplyKG Dataset Catalogue")))
    g.add((catalog, DCTERMS.description, Literal("DCAT catalogue for the SupplyKG semantic data management prototype.")))
    g.add((catalog, DCTERMS.creator, author))
    g.add((catalog, DCTERMS.issued, Literal(str(date.today()), datatype=XSD.date)))

    datasets = [
        ("dataset/dataco_supply_chain", "DataCo Smart Supply Chain sample", "Supply-chain orders, products, shipment modes, delivery status and late-delivery risk."),
        ("dataset/supply_chain_disruptions", "Supply Chain Disruption and Recovery sample", "Disruption events, severity, recovery information and affected sectors."),
        ("dataset/supplykg_rdf", "SupplyKG RDF graph", "Integrated RDF graph generated from processed supply-chain and disruption datasets."),
    ]

    for local, title, desc in datasets:
        ds = URIRef(BASE_URI + local)
        dist = URIRef(str(ds) + "/distribution/turtle")
        g.add((ds, RDF.type, DCAT.Dataset))
        g.add((ds, DCTERMS.title, Literal(title)))
        g.add((ds, DCTERMS.description, Literal(desc)))
        g.add((ds, DCTERMS.creator, author))
        g.add((ds, DCTERMS.issued, Literal(str(date.today()), datatype=XSD.date)))
        g.add((catalog, DCAT.dataset, ds))
        g.add((ds, DCAT.distribution, dist))
        g.add((dist, RDF.type, DCAT.Distribution))
        g.add((dist, DCTERMS.format, Literal("text/turtle")))

    out = RDF_DIR / "dcat_catalog.ttl"
    g.serialize(out, format="turtle")
    print(f"Saved {out}")


if __name__ == "__main__":
    build_catalog()
