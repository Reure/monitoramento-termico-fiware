"""Importa o template original em uma instância Draco isolada e vazia."""
import os
import json
import sys
import time
import urllib.request
from pathlib import Path

BASE = f"http://127.0.0.1:{os.environ.get('IOT_PORTA_DRACO', '49090')}/nifi-api"
ROOT = Path(sys.argv[1])


def api(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read()
        return json.loads(raw) if raw else None


flow = api('GET', '/flow/process-groups/root')['processGroupFlow']
group = flow['id']
processors = flow['flow']['processors']
if processors:
    expected = {'ListenHTTP', 'NGSIToPostgreSQL'}
    if {entry['component']['name'] for entry in processors} != expected:
        raise RuntimeError('Fluxo existente incompatível')
    api('PUT', f'/flow/process-groups/{group}', {'id': group, 'state': 'RUNNING'})
    sys.exit(0)
xml = (ROOT / 'configuracoes/fluxo-historico.xml').read_bytes()
boundary = 'modelofluxohistorico'
data = (f'--{boundary}\r\nContent-Disposition: form-data; name="template"; filename="fluxo.xml"\r\nContent-Type: application/xml\r\n\r\n'.encode()
        + xml + f'\r\n--{boundary}--\r\n'.encode())
req = urllib.request.Request(BASE + f'/process-groups/{group}/templates/upload',
                             data=data, headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
with urllib.request.urlopen(req, timeout=30) as response:
    import xml.etree.ElementTree as ET
    raw = response.read()
    try:
        template = json.loads(raw)['template']['id']
    except json.JSONDecodeError:
        template = ET.fromstring(raw).findtext('.//id')
api('POST', f'/process-groups/{group}/template-instance', {'templateId': template, 'originX': 0, 'originY': 0})
services = api('GET', f'/flow/process-groups/{group}/controller-services')['controllerServices']
for service in services:
    sid = service['id']
    api('PUT', f'/controller-services/{sid}', {'revision': service['revision'], 'component': {'id': sid, 'properties': {'Password': os.environ["IOT_POSTGRES_SENHA"]}}})
    current = api('GET', f'/controller-services/{sid}')
    api('PUT', f'/controller-services/{sid}/run-status', {'revision': current['revision'], 'state': 'ENABLED'})
    for attempt in range(30):
        current = api('GET', f'/controller-services/{sid}')
        if current['component']['state'] == 'ENABLED':
            break
        time.sleep(1)
    else:
        raise RuntimeError('Pool não habilitou em 30 segundos')
api('PUT', f'/flow/process-groups/{group}', {'id': group, 'state': 'RUNNING'})
print('Template importado, pool habilitado e fluxo iniciado:', group)
