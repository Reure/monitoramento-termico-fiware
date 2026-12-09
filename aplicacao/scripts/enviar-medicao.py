"""Reutiliza a prova modelagem de refrigeradores sem publicar administração no perfil restrito."""
import json
import runpy
import subprocess
import sys
from pathlib import Path

original = runpy.run_path(str(Path(__file__).with_name('verificar-fluxo-medicao.py')))


def get_internal(url, headers=None):
    url = url.replace(original['ORION'].split('/ngsi-ld')[0].split('//')[1], 'orion-ld:1026').replace(original['NIFI'].split('/nifi-api')[0].split('//')[1], 'draco:9090')
    node = '''
const http = require('http');
const req = http.get(process.argv[1], {headers: JSON.parse(process.argv[2])}, res => {
  let body = ''; res.on('data', part => body += part);
  res.on('end', () => { if (res.statusCode !== 200) { console.error('HTTP ' + res.statusCode); process.exitCode = 1; } else process.stdout.write(body); });
});
req.setTimeout(10000, () => req.destroy(new Error('timeout')));
req.on('error', e => { console.error(e.message); process.exitCode = 1; });
'''
    result = subprocess.run(['docker','compose','exec','-T','iot-agent','node','-e',node,url,json.dumps(headers or {})],cwd=original['ROOT'],capture_output=True,text=True,check=True)
    return json.loads(result.stdout)


original['main'].__globals__['get'] = get_internal
original['main'](Path(sys.argv[1]), float(sys.argv[2]))
