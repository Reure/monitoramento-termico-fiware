import json
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'aplicacao'


class CadastroTest(unittest.TestCase):
    def test_cadastro_sintetico(self):
        registros = json.loads(subprocess.check_output(
            [sys.executable, APP / 'dados-academicos/preparar-cadastro.py']
        ))
        self.assertEqual(Counter(item['type'] for item in registros),
                         {'UBS': 20, 'VaccineStock': 69, 'Refrigerador': 10})
        ids = {item['id'] for item in registros if item['type'] == 'UBS'}
        self.assertEqual(len({item['id'] for item in registros}), 99)
        catalogo = json.loads((APP / 'dados-academicos/fontes-localizacoes.json').read_text())
        self.assertEqual(len(catalogo), 20)
        self.assertEqual(
            next(item for item in registros if item["id"].endswith(":UBS_ALECRIM"))
            ["location"]["value"]["coordinates"],
            [-35.2151367, -5.7938763],
        )
        for item in registros:
            self.assertIs(item['dadosSimulados']['value'], True)
            self.assertEqual(item['@context'][0],
                             'https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld')
            self.assertNotIn('status', item['@context'][1])
            if item['type'] != 'UBS':
                self.assertIn(item['ubs']['object'], ids)


class ConfiguracaoTest(unittest.TestCase):
    def test_exemplo_sem_credenciais(self):
        env = (ROOT / '.env.example').read_text().splitlines()
        for name in ('POSTGRES_SENHA', 'GRAFANA_SENHA', 'TOKEN_GATEWAY', 'TOKEN_MAPA', 'CHAVE_SENSOR'):
            self.assertIn(f'IOT_{name}=', env)

    def test_composicao_isolada(self):
        for path in APP.glob('composicao*.yml'):
            compose = path.read_text()
            self.assertNotRegex(compose, r'(?m)^name:|external:|container_name:')
            for line in compose.splitlines():
                if line.strip().startswith('- "') and ('}:' in line or '127.0.0.1' in line):
                    self.assertIn('127.0.0.1:', line)


class MapaTest(unittest.TestCase):
    def test_autorizacao_e_falha_upstream(self):
        import runpy
        from http.client import HTTPException
        from types import SimpleNamespace
        from unittest.mock import Mock

        handler_type = runpy.run_path(str(APP / 'mapa-ubs/servidor.py'))['MapaHandler']
        handler = object.__new__(handler_type)
        handler.path = '/api/mapa'
        handler.server = SimpleNamespace(token_mapa='mapa', token_gateway='gateway')
        handler.consultar = Mock(return_value=[])
        handler.responder = Mock()
        handler.log_error = Mock()

        for headers in ({}, {'Authorization': 'Bearer gateway'}):
            handler.headers = headers
            handler.do_GET()
            self.assertEqual(handler.responder.call_args.args[0], 401)
        handler.consultar.assert_not_called()

        handler.headers = {'Authorization': 'Bearer mapa'}
        handler.do_GET()
        status, _, body = handler.responder.call_args.args
        self.assertEqual(status, 200)
        self.assertEqual(set(json.loads(body)), {'UBS', 'VaccineStock', 'Refrigerador'})
        handler.consultar.side_effect = HTTPException()
        handler.do_GET()
        self.assertEqual(handler.responder.call_args.args[0], 502)
