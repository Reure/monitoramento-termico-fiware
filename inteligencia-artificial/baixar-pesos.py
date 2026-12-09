"""Baixa o manifesto público do Ollama e verifica cada blob por SHA-256."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen

registro = "https://registry.ollama.ai/v2/library/qwen2.5"
with urlopen(f"{registro}/manifests/1.5b", timeout=30) as origem:
    manifesto = origem.read()
digest = sha256(manifesto).hexdigest()
if digest != "65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b":
    raise SystemExit(f"Manifesto inesperado: {digest}")

raiz = Path(sys.argv[1])
blobs = raiz / "blobs"
blobs.mkdir(parents=True, exist_ok=True)
dados = json.loads(manifesto)
for camada in [dados["config"], *dados["layers"]]:
    algoritmo, esperado = camada["digest"].split(":", 1)
    destino = blobs / f"{algoritmo}-{esperado}"
    if not destino.exists():
        parcial = destino.with_suffix(".part")
        with urlopen(f"{registro}/blobs/{camada['digest']}", timeout=30) as origem, parcial.open("wb") as arquivo:
            shutil.copyfileobj(origem, arquivo, length=2**20)
        if parcial.stat().st_size != camada["size"]:
            raise SystemExit(f"Tamanho incorreto para {camada['digest']}")
        with parcial.open("rb") as arquivo:
            if file_digest(arquivo, "sha256").hexdigest() != esperado:
                raise SystemExit(f"SHA-256 incorreto para {camada['digest']}")
        parcial.rename(destino)
    else:
        with destino.open("rb") as arquivo:
            if file_digest(arquivo, "sha256").hexdigest() != esperado:
                raise SystemExit(f"SHA-256 incorreto no cache: {camada['digest']}")
    print(camada["digest"], camada["size"], flush=True)

destino = raiz / "manifests/registry.ollama.ai/library/qwen2.5/1.5b"
destino.parent.mkdir(parents=True, exist_ok=True)
destino.write_bytes(manifesto)
print(f"manifesto sha256:{digest}")
