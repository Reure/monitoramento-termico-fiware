"""Aguarda os dois processadores do Draco sem enviar medições."""
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = """
const http = require('http');
const req = http.get('http://draco:9090/nifi-api/flow/process-groups/root', res => {
  let body = '';
  res.on('data', part => body += part);
  res.on('end', () => {
    try {
      const processors = JSON.parse(body).processGroupFlow.flow.processors;
      const states = Object.fromEntries(processors.map(p => [p.component.name, p.component.state]));
      process.exitCode = states.ListenHTTP === 'RUNNING' && states.NGSIToPostgreSQL === 'RUNNING' ? 0 : 1;
    } catch { process.exitCode = 1; }
  });
});
req.setTimeout(4000, () => req.destroy());
req.on('error', () => { process.exitCode = 1; });
"""

deadline = time.monotonic() + 240
while time.monotonic() < deadline:
    try:
        result = subprocess.run(
            ['docker', 'compose', 'exec', '-T',
             'iot-agent', 'node', '-e', CHECK],
            cwd=ROOT, capture_output=True, timeout=8,
        )
        if result.returncode == 0:
            print('Draco pronto: ListenHTTP e NGSIToPostgreSQL em RUNNING.')
            break
    except subprocess.TimeoutExpired:
        pass
    time.sleep(3)
else:
    raise SystemExit('Draco não ficou pronto em quatro minutos. Consulte os logs antes de enviar dados.')
