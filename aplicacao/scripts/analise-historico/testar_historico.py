from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from threading import Thread
import unittest
from unittest.mock import Mock
from historico import INSTRUCAO, analisar, ollama, periodo

LINHAS = [
    ("2026-12-07T07:05:40Z", "5.687", "CEL"),
    ("2026-12-07T07:07:01Z", "5.693", "CEL"),
]


class HistoricoTest(unittest.TestCase):
    def test_fundamentado(self):
        modelo = Mock(return_value=[2, 1])
        resultado = analisar(LINHAS, *periodo("2026-12-07T04:00:00-03:00", "2026-12-07T07:10:00Z"), modelo)
        self.assertEqual(resultado["status"], "ok")
        self.assertEqual(resultado["estatisticas"]["media"], "5.690")
        self.assertEqual(resultado["destaques"][0]["temperatura"], "5.693")
        self.assertEqual(modelo.call_args.args[0]["inicio"], "2026-12-07T07:00:00Z")

    def test_protocolo_ollama(self):
        recebidos = []

        class ServidorSimulado(BaseHTTPRequestHandler):
            def do_POST(self):
                corpo = self.rfile.read(int(self.headers["Content-Length"]))
                recebidos.append((self.path, json.loads(corpo)))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"response": json.dumps({"indices": [1, 2]})}).encode())

            def log_message(self, *_args):
                pass

        with HTTPServer(("127.0.0.1", 0), ServidorSimulado) as servidor:
            servidor.timeout = 3
            thread = Thread(target=servidor.handle_request)
            thread.start()
            try:
                resultado = analisar(LINHAS, "inicio", "fim",
                                     lambda dados: ollama(dados, "teste", servidor.server_port))
            finally:
                thread.join()

        self.assertEqual(resultado["status"], "ok")
        (rota, chamada), = recebidos
        self.assertEqual(rota, "/api/generate")
        self.assertEqual(chamada["model"], "teste")
        self.assertEqual(chamada["system"], INSTRUCAO)
        self.assertEqual(json.loads(chamada["prompt"])["medicoes"], resultado["medicoes"])

    def test_vazio(self):
        modelo = Mock()
        self.assertEqual(analisar([], "inicio", "fim", modelo)["status"], "sem_dados")
        modelo.assert_not_called()

    def test_falha(self):
        modelo = Mock(side_effect=TimeoutError)
        resultado = analisar(LINHAS, "inicio", "fim", modelo)
        self.assertEqual(resultado["status"], "analise_indisponivel")
        self.assertEqual(resultado["estatisticas"]["contagem"], 2)
        modelo.assert_called_once()

    def test_referencia_inventada(self):
        self.assertEqual(analisar(LINHAS, "inicio", "fim", Mock(return_value=[3]))["status"],
                         "analise_indisponivel")

    def test_dado_invalido(self):
        modelo = Mock()
        with self.assertRaises(ValueError):
            analisar([("2026-12-07T07:05:40Z", "NaN", "CEL")], "inicio", "fim", modelo)
        modelo.assert_not_called()

    def test_periodo_sem_fuso(self):
        with self.assertRaises(ValueError):
            periodo("2026-12-07T07:00:00", "2026-12-07T07:10:00Z")
