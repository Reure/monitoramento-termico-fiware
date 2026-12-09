"""Cria o painel de refrigeradores usando o datasource PostgreSQL de integração térmica."""
import base64
import json
import os
import runpy
import sys
from datetime import datetime
from pathlib import Path

integration = runpy.run_path(str(Path(__file__).with_name("cadastrar-modelos.py")))
ROOT = integration["ROOT"]
request = integration["request"]
BASE = f"http://127.0.0.1:{os.environ.get('IOT_PORTA_GRAFANA', '53101')}"
HEADERS = {"Authorization": "Basic " + base64.b64encode((os.environ.get("IOT_GRAFANA_USUARIO", "admin") + ":" + os.environ["IOT_GRAFANA_SENHA"]).encode()).decode(),
           "Content-Type": "application/json"}


def api(path, body=None):
    _, raw = request(BASE + path, HEADERS, body)
    return json.loads(raw)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    dashboard = json.loads((ROOT / "configuracoes/painel-refrigeradores.json").read_text())
    panel = dashboard["panels"][0]
    result = api("/api/dashboards/db", {"dashboard": dashboard, "overwrite": True})
    if not (out / "orion.json").is_file():
        print(result["url"])
        return
    response = api("/api/ds/query", {
        "from": "now-30m", "to": "now",
        "queries": [dict(panel["targets"][0], intervalMs=1000, maxDataPoints=1000)],
    })
    (out / "grafana-query.json").write_text(json.dumps(response, indent=2))
    frames = response["results"]["A"]["frames"]
    entity = json.loads((out / "orion.json").read_text())
    reading = entity[integration["VOCAB"] + "temperature"]
    milliseconds = int(datetime.fromisoformat(reading["observedAt"]).timestamp()) * 1000
    assert any(
        (milliseconds, reading["value"]) in zip(*frame["data"]["values"])
        for frame in frames
    ), response
    print(result["url"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
