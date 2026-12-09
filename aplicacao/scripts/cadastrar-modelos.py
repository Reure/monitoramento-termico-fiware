"""Cadastra os modelos acadêmicos sem sobrescrever entidades já existentes."""
import os
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ORION = f"http://127.0.0.1:{os.environ.get('IOT_PORTA_ORION', '41026')}/ngsi-ld/v1"
IOT = f"http://127.0.0.1:{os.environ.get('IOT_PORTA_IOT_AGENT', '44041')}"
VOCAB = "https://example.org/iot/"
REF = "urn:ngsi-ld:Refrigerador:REF_001"
SUB = "urn:ngsi-ld:Subscription:historico-refrigeradores"
DEVICE = "sensor-ref-001-http"
KEY = os.environ.get("IOT_CHAVE_SENSOR", "")
LD = {"NGSILD-Tenant": "monitoramento", "Accept": "application/ld+json",
      "Content-Type": "application/ld+json"}
FIWARE = {"fiware-service": "monitoramento", "fiware-servicepath": "/",
          "Content-Type": "application/json"}


def request(url, headers, payload=None, *, method=None, allowed=()):
    data = None if payload is None else json.dumps(payload).encode()
    try:
        with urlopen(Request(url, data=data, headers=headers, method=method), timeout=20) as response:
            return response.status, response.read()
    except HTTPError as error:
        body = error.read()
        if error.code in allowed:
            return error.code, body
        safe_url = url.split("?", 1)[0]
        raise RuntimeError(f"{safe_url}: HTTP {error.code}") from None


def main(out):
    if not KEY:
        raise RuntimeError("IOT_CHAVE_SENSOR deve ser definida")
    out.mkdir(parents=True, exist_ok=True)
    lot = json.loads(subprocess.check_output(
        [sys.executable, ROOT / "dados-academicos/preparar-cadastro.py"]
    ))
    assert Counter(e["type"] for e in lot) == {"UBS": 20, "Refrigerador": 10, "VaccineStock": 69}
    assert len({e["id"] for e in lot}) == len(lot)

    statuses = {}
    expected = {entity["id"]: entity for entity in lot}
    for entity in lot:
        code, _ = request(ORION + "/entities", LD, entity, allowed=(409,))
        statuses[entity["id"]] = code

    for kind in ("UBS", "Refrigerador", "VaccineStock"):
        query = urlencode({"type": VOCAB + kind, "limit": 100})
        _, body = request(ORION + "/entities?" + query, LD)
        (out / f"consulta-{kind}.json").write_bytes(body)
        found = {entity["id"]: entity for entity in json.loads(body)}
        selected = {eid for eid, entity in expected.items() if entity["type"] == kind}
        assert selected <= found.keys(), selected - found.keys()
        for eid in selected:
            actual = found[eid]
            assert actual["type"] in {VOCAB + kind, kind} and actual["@context"], actual
            for field, value in expected[eid].items():
                if field in ("id", "type", "@context"):
                    continue
                observed = actual.get(field, actual.get(VOCAB + field))
                if field == "temperature" and "observedAt" in (observed or {}):
                    assert observed["type"] == "Property" and observed["unitCode"] == "CEL"
                    continue
                assert observed == value, (eid, field, observed, value)
        print(kind, len(selected))

    service = json.loads((ROOT / "entidades/servico-iot.json").read_text())
    service["services"][0].update(apikey=KEY, entity_type=VOCAB + "Refrigerador")
    device = json.loads((ROOT / "entidades/sensor-iot.json").read_text())
    device["devices"][0].update(device_id=DEVICE, apikey=KEY, entity_name=REF,
                                entity_type=VOCAB + "Refrigerador")
    for path, payload in [("/iot/services", service), ("/iot/devices", device)]:
        code, _ = request(IOT + path, FIWARE, payload, allowed=(409,))
        statuses[path] = code

    _, body = request(IOT + "/iot/services", FIWARE)
    expected_service = service["services"][0]
    services = json.loads(body)["services"]
    matches = [candidate for candidate in services
               if candidate.get("apikey") == KEY and candidate.get("resource") == expected_service["resource"]]
    if (len(matches) != 1 or matches[0].get("entity_type") != expected_service["entity_type"]
            or matches[0].get("service") != FIWARE["fiware-service"]
            or matches[0].get("subservice") != FIWARE["fiware-servicepath"]):
        raise RuntimeError("Serviço IoT cadastrado é incompatível")

    _, body = request(IOT + "/iot/devices/" + DEVICE, FIWARE)
    provisioned = json.loads(body)
    assert provisioned["entity_name"] == REF
    if provisioned.get("apikey") != KEY:
        raise RuntimeError("Chave do dispositivo cadastrado é incompatível")
    assert provisioned["transport"] == "HTTP"
    assert provisioned["entity_type"] == VOCAB + "Refrigerador"
    assert provisioned["attributes"] == device["devices"][0]["attributes"]

    subscription = json.loads((ROOT / "entidades/assinatura-historico.json").read_text())
    code, _ = request(ORION + "/subscriptions", LD, subscription, allowed=(409,))
    statuses[SUB] = code
    _, body = request(ORION + "/subscriptions/" + SUB, LD)
    actual = json.loads(body)
    if actual.get("isActive") is not True or actual.get("status") != "active":
        raise RuntimeError(
            f"Assinatura {SUB} sem estado ativo confirmado no Orion-LD "
            f"(isActive={actual.get('isActive')!r}, status={actual.get('status')!r}). "
            "Reative a assinatura no tenant monitoramento via PATCH com isActive=true, "
            "confirme status=active e rode novamente bash executar.sh iniciar."
        )
    assert actual["entities"] == [{"type": VOCAB + "Refrigerador"}] or actual["entities"] == subscription["entities"], actual
    assert actual["notification"]["endpoint"] == subscription["notification"]["endpoint"], actual
    assert actual["notification"]["attributes"] in [["temperature"], [VOCAB + "temperature"]], actual
    assert actual["watchedAttributes"] in [["temperature"], [VOCAB + "temperature"]], actual
    (out / "cadastro-http.json").write_text(json.dumps(statuses, indent=2))
    print(Counter(statuses.values()))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
