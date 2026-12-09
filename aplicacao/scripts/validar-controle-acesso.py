"""Verifica o contrato HTTP das consultas protegidas sem exibir credenciais."""
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base_url = f"http://127.0.0.1:{os.environ.get('IOT_PORTA_GATEWAY', '53102')}"
token = os.environ["IOT_TOKEN_GATEWAY"]
wrong_token = ("1" if token[0] == "0" else "0") + token[1:]
valid_header = {"Authorization": f"Bearer {token}"}


def verify(path, label, expected, headers=None, method="GET"):
    try:
        with urlopen(Request(base_url + path, headers=headers or {}, method=method), timeout=8) as response:
            status, response_headers, body = response.status, response.headers, response.read()
    except HTTPError as error:
        status, response_headers, body = error.code, error.headers, None
    print(f"{path} | {label} | HTTP {status} (esperado {expected})", flush=True)
    assert status == expected, (path, label)
    if status == 401:
        assert response_headers.get("WWW-Authenticate") == 'Bearer realm="ubs"'
    if status == 200:
        assert response_headers.get_content_type() == "application/ld+json"
        return json.loads(body)


for path, kind, count in (
    ("/api/ubs", "UBS", 20),
    ("/api/vaccine-stocks", "VaccineStock", 69),
    ("/api/refrigeradores", "Refrigerador", 10),
):
    verify(path, "sem token", 401)
    verify(path, "token inválido", 401, {"Authorization": f"Bearer {wrong_token}"})
    verify(path, "método não permitido", 405, valid_header, method="POST")
    data = verify(path, "token válido", 200, valid_header)
    ids = {entity["id"] for entity in data}
    assert len(data) == len(ids) == count
    assert all(entity_id.startswith(f"urn:ngsi-ld:{kind}:") for entity_id in ids)
    overridden = verify(
        path + "?limit=1&type=Outro",
        "consulta fixa",
        200,
        {**valid_header, "NGSILD-Tenant": "outro", "Accept": "text/plain"},
    )
    assert {entity["id"] for entity in overridden} == ids
    print(f"{kind}: {len(ids)} IDs distintos", flush=True)

verify("/ngsi-ld/v1/entities", "caminho interno", 404, valid_header)
