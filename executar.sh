#!/usr/bin/env bash
set -euo pipefail
raiz="$(cd "$(dirname "$0")" && pwd)"
comando="${1:-ajuda}"
if [[ "$comando" == configurar ]]; then
    umask 077
    valores=()
    for chave in IOT_POSTGRES_SENHA IOT_GRAFANA_SENHA IOT_TOKEN_GATEWAY IOT_TOKEN_MAPA IOT_CHAVE_SENSOR; do
        valores+=("$chave=$(openssl rand -hex 32)")
    done
    (
        set -o noclobber
        { printf 'COMPOSE_PROJECT_NAME=iot-ubs-%s\n' "$(openssl rand -hex 6)"
          printf '%s\n' "${valores[@]}"
          sed -n '/^IOT_PORTA_/p' "$raiz/.env.example"
        } > "$raiz/.env"
    )
    exit
fi
if [[ "$comando" == testar ]]; then
    cd "$raiz"
    bash tests/verificar.sh
    exit
fi
if [[ "$comando" == ajuda ]]; then
    echo 'configurar | iniciar | mapa | token | seguranca | medir VALOR | ia INICIO FIM [--somente-historico] | testar | estado | parar'
    exit
fi
while IFS='=' read -r chave valor; do
    case "$chave" in
        ''|\#*) continue ;;
        COMPOSE_PROJECT_NAME|IOT_PORTA_*|IOT_POSTGRES_SENHA|IOT_GRAFANA_SENHA|IOT_TOKEN_MAPA|IOT_TOKEN_GATEWAY|IOT_CHAVE_SENSOR)
            [[ "$chave" =~ ^[A-Z_0-9]+$ && "$valor" =~ ^[a-z0-9_-]+$ ]] || exit 2
            export "$chave=$valor" ;;
        *) echo "Variável desconhecida em .env: $chave" >&2; exit 2 ;;
    esac
done < "$raiz/.env"
[[ "${COMPOSE_PROJECT_NAME:-}" =~ ^iot-ubs-[a-z0-9][a-z0-9_-]*$ ]] || exit 2
cd "$raiz/aplicacao"
export COMPOSE_ENV_FILES="$raiz/.env"
export COMPOSE_FILE=composicao.yml:composicao.restrita.yml:composicao.demonstracao.yml
case "$comando" in
    iniciar) python3 preparar-ambiente.py ;;
    mapa) exec python3 mapa-ubs/servidor.py ;;
    token) printf '%s\n' "${IOT_TOKEN_MAPA:?Execute configurar}" ;;
    seguranca) python3 scripts/validar-controle-acesso.py ;;
    medir)
        python3 scripts/aguardar-processadores.py
        python3 scripts/enviar-medicao.py evidencias/medicao "${2:?Informe a temperatura}"
        python3 scripts/configurar-painel.py evidencias/medicao ;;
    ia) bash "$raiz/inteligencia-artificial/consultar.sh" "${@:2}" ;;
    estado) docker compose ps ;;
    parar) docker compose stop ;;
    *) echo "Comando desconhecido: $comando" >&2; exit 2 ;;
esac
