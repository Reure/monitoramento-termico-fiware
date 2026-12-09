#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -B -m unittest discover -v -s tests
python3 -B -m unittest discover -v -s aplicacao/scripts/analise-historico -p 'testar_*.py'
python3 -B - <<'PY'
import ast
import json
import xml.etree.ElementTree as ET
from pathlib import Path

for root in ('aplicacao', 'tests', 'inteligencia-artificial'):
    for path in Path(root).rglob('*'):
        if any(part.startswith('evidencias') for part in path.parts) or not path.is_file():
            continue
        if path.suffix == '.py':
            ast.parse(path.read_bytes(), filename=str(path))
        elif path.suffix in {'.json', '.jsonld'}:
            json.loads(path.read_bytes())
        elif path.suffix == '.xml':
            ET.parse(path)
PY
for script in executar.sh inteligencia-artificial/consultar.sh tests/verificar.sh; do
    bash -n "$script"
done
node --check aplicacao/mapa-ubs/mapa.js
node --check aplicacao/mapa-ubs/bibliotecas/leaflet.js
