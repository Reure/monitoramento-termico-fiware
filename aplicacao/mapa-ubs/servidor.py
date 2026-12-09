"""Serve o mapa acadêmico em loopback e consulta as rotas protegidas."""
import json
import os
import re
from hmac import compare_digest
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROTAS = {
    "UBS": "/api/ubs",
    "VaccineStock": "/api/vaccine-stocks",
    "Refrigerador": "/api/refrigeradores",
}
FILES = {
    "/bibliotecas/leaflet.js": ("bibliotecas/leaflet.js", "text/javascript"),
    "/bibliotecas/leaflet.css": ("bibliotecas/leaflet.css", "text/css"),
    "/": ("inicio.html", "text/html"),
    "/mapa.js": ("mapa.js", "text/javascript"),
    "/mapa.css": ("mapa.css", "text/css"),
}


class MapaHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/mapa":
            recebido = self.headers.get("Authorization", "").encode()
            esperado = f"Bearer {self.server.token_mapa}".encode()
            if not compare_digest(recebido, esperado):
                self.responder(401, "application/json", b'{"erro":"Acesso negado"}', autenticar=True)
                return
            try:
                dados = {tipo: self.consultar(rota) for tipo, rota in ROTAS.items()}
            except (HTTPException, OSError, ValueError) as error:
                self.log_error("Consulta ao gateway: %s", type(error).__name__)
                self.responder(502, "application/json", b'{"erro":"Gateway indisponivel"}')
                return
            self.responder(200, "application/json", json.dumps(dados).encode())
        elif self.path in FILES:
            nome, mime = FILES[self.path]
            self.responder(200, mime, (Path(__file__).parent / nome).read_bytes())
        else:
            self.send_error(404)

    def consultar(self, rota):
        conexao = HTTPConnection("127.0.0.1", self.server.porta_gateway, timeout=5)
        try:
            conexao.request("GET", rota, headers={
                "Authorization": f"Bearer {self.server.token_gateway}",
                "Accept": "application/ld+json",
            })
            resposta = conexao.getresponse()
            if resposta.status != 200:
                raise HTTPException(f"{rota}: HTTP {resposta.status}")
            entidades = json.load(resposta)
            if not isinstance(entidades, list):
                raise ValueError("Resposta inesperada do gateway")
            return entidades
        finally:
            conexao.close()

    def responder(self, status, mime, corpo, *, autenticar=False):
        self.send_response(status)
        self.send_header("Content-Type", f"{mime}; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        if autenticar:
            self.send_header("WWW-Authenticate", 'Bearer realm="mapa-ubs"')
        self.end_headers()
        self.wfile.write(corpo)


def token(variavel):
    valor = os.environ.get(variavel, "")
    if not re.fullmatch(r"[0-9a-f]{64}", valor):
        raise SystemExit(f"{variavel} deve conter 64 caracteres hexadecimais minúsculos.")
    return valor


if __name__ == "__main__":
    token_gateway = token("IOT_TOKEN_GATEWAY")
    token_mapa = token("IOT_TOKEN_MAPA")
    if token_gateway == token_mapa:
        raise SystemExit("Use tokens distintos para o mapa e para o gateway.")
    porta_mapa = int(os.environ.get("IOT_PORTA_MAPA", "53190"))
    porta_gateway = int(os.environ.get("IOT_PORTA_GATEWAY", "53102"))
    with ThreadingHTTPServer(("127.0.0.1", porta_mapa), MapaHandler) as servidor:
        servidor.token_gateway = token_gateway
        servidor.token_mapa = token_mapa
        servidor.porta_gateway = porta_gateway
        print(f"Mapa UBS em http://127.0.0.1:{servidor.server_port}", flush=True)
        servidor.serve_forever()
