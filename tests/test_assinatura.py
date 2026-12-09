import io
import json
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

APP = Path(__file__).resolve().parents[1] / "aplicacao"


class AssinaturaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lote = json.loads(subprocess.check_output(
            [sys.executable, APP / "dados-academicos/preparar-cadastro.py"]
        ))

    def executar_cadastro(self, estado, codigo_post):
        with patch.dict("os.environ", {"IOT_CHAVE_SENSOR": "chave-sintetica"}):
            main = runpy.run_path(str(APP / "scripts/cadastrar-modelos.py"))["main"]
        respostas = {}

        def request(url, headers, payload=None, *, allowed=()):
            endereco = urlsplit(url)
            caminho = endereco.path
            if payload is not None:
                respostas[caminho] = payload
                return codigo_post, b""
            if caminho.endswith("/entities"):
                tipo = parse_qs(endereco.query)["type"][0].rsplit("/", 1)[-1]
                resposta = [item for item in self.lote if item["type"] == tipo]
            elif caminho == "/iot/services":
                servico = respostas[caminho]["services"][0]
                resposta = {"services": [dict(servico, service="monitoramento", subservice="/")]}
            elif caminho.startswith("/iot/devices/"):
                resposta = respostas["/iot/devices"]["devices"][0]
            else:
                self.assertEqual(caminho, "/ngsi-ld/v1/subscriptions/" + main.__globals__["SUB"])
                resposta = dict(respostas["/ngsi-ld/v1/subscriptions"], **estado)
            return 200, json.dumps(resposta).encode()

        with (TemporaryDirectory() as pasta,
              patch.dict(main.__globals__, {"request": request}),
              redirect_stdout(io.StringIO())):
            main(Path(pasta))
            return json.loads((Path(pasta) / "cadastro-http.json").read_text())

    def test_recusa_assinatura_inativa(self):
        for codigo in (201, 409):
            for estado in (
                {"isActive": False, "status": "paused"},
                {"isActive": True, "status": "paused"},
                {"isActive": True, "status": "expired"},
                {"isActive": False, "status": "active"},
                {"isActive": True},
                {"status": "active"},
            ):
                with self.subTest(codigo=codigo, estado=estado):
                    with self.assertRaisesRegex(RuntimeError, r"historico-refrigeradores.*Reative"):
                        self.executar_cadastro(estado, codigo)

    def test_aceita_assinatura_ativa(self):
        for codigo in (201, 409):
            with self.subTest(codigo=codigo):
                evidencias = self.executar_cadastro({"isActive": True, "status": "active"}, codigo)
                self.assertEqual(evidencias["urn:ngsi-ld:Subscription:historico-refrigeradores"], codigo)
