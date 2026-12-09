"""Gera no stdout o lote NGSI-LD para revisão antes do cadastro."""
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
VOCAB = "https://example.org/iot/"
CORE = "https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld"


def normalize(record):
    entity_type = record["type"]
    entity = {"id": f"urn:ngsi-ld:{entity_type}:{record['id']}", "type": entity_type}
    context = {entity_type: VOCAB + entity_type}
    for key, value in record.items():
        if key in ("id", "type"):
            continue
        if key == "location":
            entity[key] = {"type": "GeoProperty", "value": value}
        elif key == "ubsId":
            context["ubs"] = VOCAB + "ubs"
            entity["ubs"] = {"type": "Relationship", "object": f"urn:ngsi-ld:UBS:{value}"}
        else:
            term = "temperature" if key == "temperatura" else key
            if term != "status":
                context[term] = VOCAB + term
            entity[term] = {"type": "Property", "value": value}
            if term == "temperature":
                entity[term]["unitCode"] = "CEL"
    entity["@context"] = [CORE, context]
    return entity


if __name__ == "__main__":
    entities = []
    for filename in ("UBS.json", "Refrigerador.json", "Estoque_vacina.json"):
        records = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
        entities.extend(normalize(record) for record in records)
    print(json.dumps(entities, ensure_ascii=False, indent=2, allow_nan=False))
