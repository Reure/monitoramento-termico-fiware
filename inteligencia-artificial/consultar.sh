#!/usr/bin/env bash
set -euo pipefail

pasta_ia="$(cd "$(dirname "$0")" && pwd)"
pasta_projeto="$(cd "$pasta_ia/../aplicacao" && pwd)"
cache="$pasta_ia/../modelos/ollama"
imagem=ollama/ollama@sha256:8079c3b9ed3c128e1eb2f5f59157f5ad895b7050eb8a9fcd4c06f496b282c3fd
porta="${IOT_PORTA_OLLAMA:-43114}"
export IOT_PORTA_OLLAMA="$porta"
inicio="${1:?Informe o início em RFC 3339}"
fim="${2:?Informe o fim em RFC 3339}"

cd "$pasta_projeto"
export COMPOSE_FILE=composicao.yml:composicao.restrita.yml:composicao.demonstracao.yml
docker compose exec -T postgres pg_isready -U draco_user -d fiware_data >&2

if [[ "${3:-}" == "--somente-historico" ]]; then
    python3 "$pasta_projeto/scripts/analise-historico/historico.py" "$inicio" "$fim"
    exit
fi

cid="$(docker run --rm -d --restart=no \
    --pull never -p "127.0.0.1:$porta:11434" -e OLLAMA_NO_CLOUD=1 \
    -e OLLAMA_MODELS=/models --mount "type=bind,src=$cache,dst=/models" "$imagem")"
trap 'docker stop "$cid" >/dev/null' EXIT
python3 - <<'PY'
import json
import os
import time
from urllib.request import urlopen

for attempt in range(30):
    try:
        with urlopen(f"http://127.0.0.1:{os.environ['IOT_PORTA_OLLAMA']}/api/tags", timeout=2) as response:
            models = json.load(response)["models"]
        if any(model["name"] == "qwen2.5:1.5b" for model in models):
            break
    except OSError:
        pass
    time.sleep(1)
else:
    raise SystemExit("Ollama indisponível ou modelo ausente no cache. Confira o passo de download.")
PY
python3 "$pasta_projeto/scripts/analise-historico/historico.py" "$inicio" "$fim" --modelo-local qwen2.5:1.5b --porta-ollama "$porta"
