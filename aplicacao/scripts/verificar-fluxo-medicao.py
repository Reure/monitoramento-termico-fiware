"""Envia uma medição nova a REF_001 e registra o percurso até PostgreSQL."""
import os
import json
import runpy
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

integration = runpy.run_path(str(Path(__file__).with_name("cadastrar-modelos.py")))
request = integration["request"]
ROOT = integration["ROOT"]
ORION = integration["ORION"]
LD = integration["LD"]
REF = integration["REF"]
SUB = integration["SUB"]
TEMPERATURE = integration["VOCAB"] + "temperature"
NIFI = f"http://127.0.0.1:{os.environ.get('IOT_PORTA_DRACO', '49090')}/nifi-api"
JSON_HEADERS = {"Content-Type": "application/json"}


def get(url, headers=JSON_HEADERS):
    _, body = request(url, headers)
    return json.loads(body)


def save(out, name, record):
    (out / f"{name}.json").write_text(json.dumps(record, indent=2))


def main(out, value):
    if not 3 <= value <= 7:
        raise ValueError("Use uma temperatura na faixa acadêmica normal de 3 a 7 °C.")
    flow = get(NIFI + "/flow/process-groups/root")["processGroupFlow"]["flow"]
    states = {item["component"]["name"]: item["component"]["state"] for item in flow["processors"]}
    assert states.get("ListenHTTP") == states.get("NGSIToPostgreSQL") == "RUNNING", states
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat()
    before = get(ORION + "/subscriptions/" + SUB, LD)["notification"].get("timesSent", 0)
    url = (f"http://127.0.0.1:{os.environ.get('IOT_PORTA_INGESTAO', '57896')}/iot/json?k=" + integration["KEY"]
           + "&i=" + integration["DEVICE"])
    status, body = request(url, JSON_HEADERS, {"t": value})
    save(out, "envio", {"utc": stamp, "status": status, "device": integration["DEVICE"],
                        "payload": {"t": value}, "response": body.decode()})
    assert status == 200, (status, body)
    for _ in range(20):
        entity = get(ORION + "/entities/" + REF, LD)
        notification = get(ORION + "/subscriptions/" + SUB, LD)
        attribute = entity[TEMPERATURE]
        observed = attribute.get("observedAt")
        if (observed and datetime.fromisoformat(observed) >= datetime.fromisoformat(stamp)
                and attribute["value"] == value
                and notification["notification"].get("timesSent", 0) > before
                and notification["notification"].get("lastSuccess", "") >= observed):
            break
        time.sleep(0.25)
    else:
        raise AssertionError("A leitura nova não foi confirmada pelo Orion e pela subscription.")
    save(out, "orion", entity)
    save(out, "subscription", notification)
    sql = """COPY (SELECT * FROM monitoramento.urnx003angsix002dldx003arefrigeradorx003aref_001
            ORDER BY temperature_observedat) TO STDOUT WITH CSV HEADER;"""
    expected = datetime.fromisoformat(observed).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    for _ in range(20):
        result = subprocess.run(
            ["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "draco_user",
             "-d", "fiware_data", "-c", sql],
            cwd=ROOT, check=False, capture_output=True, text=True,
        )
        if result.returncode == 0 and f",{value},{expected},CEL" in result.stdout:
            (out / "postgres.csv").write_text(result.stdout)
            print(f"{REF}: {value} °C às {observed}.")
            return
        time.sleep(0.25)
    raise AssertionError(f"Linha esperada ausente: {value}, {expected}. {result.stderr}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), float(sys.argv[2]))
