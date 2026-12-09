# Instalação e configuração

Execute da raiz do repositório. Em Windows, use WSL com Docker integrado. O arquivo local `.env` recebe um nome de projeto exclusivo e valores aleatórios para PostgreSQL, Grafana, ingestão e os dois tokens de acesso. Guarde o arquivo junto com os volumes do projeto. As portas publicadas escutam em `127.0.0.1`.

```bash
bash executar.sh configurar
docker compose --env-file .env -f aplicacao/composicao.yml \
  -f aplicacao/composicao.restrita.yml -f aplicacao/composicao.demonstracao.yml pull
bash executar.sh iniciar
bash executar.sh estado
```

A etapa `pull` usa a rede e pode ser omitida quando as imagens já estão disponíveis localmente. O preparo usa as APIs do Orion-LD, IoT Agent, Draco e Grafana para cadastrar dados sintéticos, habilitar o fluxo e configurar o painel. As portas de administração do Orion, IoT Agent e Draco são abertas em loopback durante o preparo e removidas no perfil final.

Portas padrão da interface de mapa, Grafana, gateway e ingestão são 53190, 53101, 53102 e 57896. Altere `IOT_PORTA_*` no `.env` se alguma estiver ocupada. O mapa executa via Python em outro terminal. Encerre-o com Ctrl+C. Use `bash executar.sh parar` para suspender os contêineres e `bash executar.sh iniciar` para retomar com o mesmo projeto. Preserve as senhas originais enquanto usar seus volumes.

## Retomada com assinatura pausada

Se o preparo informar que a assinatura do histórico está inativa, reative-a no Orion-LD do seu projeto de demonstração. Execute da raiz do clone que contém o `.env` desse projeto. Ajuste a porta abaixo se mudou `IOT_PORTA_ORION`.

```bash
docker compose --env-file .env -f aplicacao/composicao.yml \
  up -d --pull never mongo-db context-server orion-ld

assinatura=http://127.0.0.1:41026/ngsi-ld/v1/subscriptions/urn:ngsi-ld:Subscription:historico-refrigeradores
curl -fSs --retry 15 --retry-all-errors --retry-delay 1 -X PATCH "$assinatura" \
  -H 'NGSILD-Tenant: monitoramento' -H 'Content-Type: application/json' \
  --data '{"isActive":true}'
curl -fSs "$assinatura" -H 'NGSILD-Tenant: monitoramento' -H 'Accept: application/ld+json'
```

Ao confirmar `isActive: true` e `status: active`, execute `bash executar.sh iniciar` para retomar o perfil final. Se o Orion informar que a assinatura expirou, confira também a validade antes de tentar novamente.
