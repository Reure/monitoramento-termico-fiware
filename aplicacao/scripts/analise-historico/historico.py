"""Análise acadêmica do histórico térmico do REF_001."""
import argparse
import csv
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import re
import subprocess
import sys

ENTIDADE = "urn:ngsi-ld:Refrigerador:REF_001"
TABELA = "monitoramento.urnx003angsix002dldx003arefrigeradorx003aref_001"
ORIGEM = f"PostgreSQL fiware_data / {TABELA} (Draco, dados acadêmicos)"
LIMITE = 500
VERSAO = "jar11-v1"
INSTRUCAO = (
    "Selecione até três leituras que representem os extremos medidos, sem repetir índices. "
    "Use somente os índices presentes em medicoes. Para uma única leitura, selecione seu índice. "
    'Responda somente com JSON no formato {"indices":[1]}. '
    "Não infira condições entre os pontos, conformidade ou segurança de vacinas."
)
SQL = f"""
BEGIN READ ONLY;
SET LOCAL statement_timeout = '3s';
SET LOCAL TIME ZONE 'UTC';
SELECT temperature_observedat, temperature, temperature_unitcode
FROM {TABELA}
WHERE entityid = :'entidade'
  AND temperature_observedat::timestamptz >= :'inicio'::timestamptz
  AND temperature_observedat::timestamptz < :'fim'::timestamptz
ORDER BY temperature_observedat::timestamptz, temperature, temperature_unitcode
LIMIT {LIMITE + 1};
COMMIT;
"""


def instante(valor):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})", valor):
        raise ValueError("Use RFC 3339 com fuso explícito e até seis casas decimais.")
    return datetime.fromisoformat(valor).astimezone(UTC)


def utc(data):
    return data.isoformat().replace("+00:00", "Z")


def periodo(inicio, fim):
    primeiro, ultimo = instante(inicio), instante(fim)
    if primeiro >= ultimo:
        raise ValueError("O início deve anteceder o fim.")
    return utc(primeiro), utc(ultimo)


def consultar(copia, inicio, fim, usuario):
    resultado = subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres", "psql", "-Xq", "--csv", "-t",
         "-U", usuario, "-d", "fiware_data", "-v", "ON_ERROR_STOP=1",
         "-v", f"entidade={ENTIDADE}", "-v", f"inicio={inicio}", "-v", f"fim={fim}"],
        input=SQL, cwd=copia, text=True, capture_output=True, check=True, timeout=15,
    )
    return list(csv.reader(resultado.stdout.splitlines()))


def analisar(linhas, inicio, fim, inferir=None):
    contexto = dict(origem=ORIGEM, entidade=ENTIDADE, inicio=inicio, fim=fim, unidade="CEL",
                    versao_instrucoes=VERSAO)
    if not linhas:
        return dict(contexto, status="sem_dados", mensagem="Sem medições no período informado.")
    if len(linhas) > LIMITE:
        raise ValueError("Período com mais de 500 medições. Consulte um intervalo menor.")

    medicoes, valores = [], []
    for indice, (horario, valor, unidade) in enumerate(linhas, 1):
        try:
            temperatura = Decimal(valor)
        except InvalidOperation as erro:
            raise ValueError("Temperatura inválida no histórico.") from erro
        if unidade != "CEL" or not temperatura.is_finite():
            raise ValueError("Temperatura inválida ou unidade incompatível no histórico.")
        medicoes.append(dict(indice=indice, horario=utc(instante(horario)), temperatura=str(temperatura)))
        valores.append(temperatura)

    estatisticas = dict(contagem=len(valores), minimo=str(min(valores)), maximo=str(max(valores)),
                        media=format(sum(valores) / len(valores), ".3f"))
    contexto.update(medicoes=medicoes, estatisticas=estatisticas)
    if inferir is None:
        return dict(contexto, status="consulta_ok", mensagem="Consulta executada sem inferência.")

    try:
        indices = inferir(contexto)
        if (not isinstance(indices, list) or not 1 <= len(indices) <= 3
                or any(type(i) is not int or not 1 <= i <= len(medicoes) for i in indices)
                or len(set(indices)) != len(indices)):
            raise ValueError("Referências inválidas.")
        destaques = [medicoes[i - 1] for i in indices]
        valores_destacados = {valores[i - 1] for i in indices}
        if not {min(valores), max(valores)} <= valores_destacados:
            raise ValueError("A seleção não cobre os extremos.")
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        return dict(contexto, status="analise_indisponivel",
                    mensagem="Análise indisponível. A consulta ao histórico foi preservada.")
    return dict(contexto, status="ok", destaques=destaques,
                mensagem="Os extremos destacados descrevem apenas as medições registradas.")


def ollama(contexto, modelo, porta):
    corpo = json.dumps(dict(model=modelo, system=INSTRUCAO, prompt=json.dumps(contexto),
                           stream=False, format="json",
                           options=dict(temperature=0, num_predict=128)))
    conexao = HTTPConnection("127.0.0.1", porta, timeout=30)
    try:
        conexao.request("POST", "/api/generate", corpo, {"Content-Type": "application/json"})
        resposta = conexao.getresponse()
        if resposta.status != 200:
            raise ValueError("O provedor retornou erro.")
        return json.loads(json.loads(resposta.read(65536))["response"])["indices"]
    finally:
        conexao.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inicio")
    parser.add_argument("fim")
    parser.add_argument("--copia", type=Path, default=Path.cwd())
    parser.add_argument("--usuario-db", default="draco_user")
    parser.add_argument("--modelo-local", help="Tag de um modelo já instalado e autorizado no Ollama local.")
    parser.add_argument("--porta-ollama", type=int, default=11434)
    args = parser.parse_args()
    try:
        inicio, fim = periodo(args.inicio, args.fim)
        linhas = consultar(args.copia, inicio, fim, args.usuario_db)
        inferir = None
        if args.modelo_local:
            def inferir(contexto):
                return ollama(contexto, args.modelo_local, args.porta_ollama)
        resultado = analisar(linhas, inicio, fim, inferir)
        if args.modelo_local and resultado["status"] in {"ok", "analise_indisponivel"}:
            resultado["modelo_solicitado"] = args.modelo_local
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
        return 2 if resultado["status"] == "analise_indisponivel" else 0
    except (ValueError, OSError, subprocess.SubprocessError) as erro:
        print(f"Falha ao consultar histórico ({type(erro).__name__}).", file=sys.stderr)
        if isinstance(erro, ValueError):
            print(erro, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
