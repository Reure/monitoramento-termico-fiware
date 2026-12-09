"""Configura a demonstração por APIs em um projeto Compose isolado."""
import json
import os
import runpy
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
OUT = ROOT / "evidencias" / "preparo"
COMPOSE = ["docker", "compose"]
PREPARO = COMPOSE + ["-f", "composicao.yml"]


def run(args):
    subprocess.run(args, cwd=ROOT, check=True)


def aguardar(porta, caminho):
    url = f"http://127.0.0.1:{porta}{caminho}"
    for _ in range(90):
        try:
            with urlopen(url, timeout=2):
                return
        except OSError:
            time.sleep(2)
    raise RuntimeError(f"Serviço indisponível: {url}")


def main():
    run(COMPOSE + ["config", "-q"])
    config = json.loads(subprocess.check_output(COMPOSE + ["config", "--format", "json"], cwd=ROOT))
    published = {name: service["ports"] for name, service in config["services"].items()
                 if service.get("ports")}
    if set(published) != {"iot-agent", "grafana", "gateway-ubs"} or any(
        port["host_ip"] != "127.0.0.1" for ports in published.values() for port in ports
    ):
        raise RuntimeError("Portas inesperadas na composição final")

    try:
        run(PREPARO + ["up", "-d", "--pull", "never"])
        aguardar(os.environ.get("IOT_PORTA_ORION", "41026"), "/version")
        aguardar(os.environ.get("IOT_PORTA_IOT_AGENT", "44041"), "/iot/about")
        aguardar(os.environ.get("IOT_PORTA_DRACO", "49090"), "/nifi-api/flow/process-groups/root")
        run([sys.executable, SCRIPTS / "cadastrar-modelos.py", OUT])
        run([sys.executable, SCRIPTS / "importar-fluxo-historico.py", ROOT])
        aguardar(os.environ.get("IOT_PORTA_GRAFANA", "53101"), "/api/health")
        painel = runpy.run_path(str(SCRIPTS / "configurar-painel.py"))
        datasource = {
            "name": "PostgreSQL acadêmico", "uid": "jar5-postgres",
            "type": "grafana-postgresql-datasource", "access": "proxy",
            "url": "postgres:5432", "user": "draco_user",
            "jsonData": {"database": "fiware_data", "sslmode": "disable", "postgresVersion": 1500},
            "secureJsonData": {"password": os.environ["IOT_POSTGRES_SENHA"]},
        }
        path = painel["BASE"] + "/api/datasources"
        status, _ = painel["request"](path + "/uid/jar5-postgres", painel["HEADERS"], allowed=(404,))
        if status == 404:
            painel["api"]("/api/datasources", datasource)
        painel["main"](OUT)
    finally:
        run(PREPARO + ["stop"])
    run(COMPOSE + ["up", "-d", "--pull", "never"])
    run([sys.executable, SCRIPTS / "aguardar-processadores.py"])


if __name__ == "__main__":
    main()
