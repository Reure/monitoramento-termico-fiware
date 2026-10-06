# Monitoramento térmico com FIWARE

## Proposta

Este MVP demonstra o monitoramento da temperatura de uma sala institucional. A solução permite consultar o estado atual e visualizar o histórico, apoiando o acompanhamento de ambientes que dependem de condições térmicas adequadas.

As leituras são simuladas por um script HTTP. A integração com sensores físicos e a implementação de alertas ficam como possibilidades de evolução.

## Arquitetura

Sensor simulado → IoT Agent JSON → Orion-LD → Draco → PostgreSQL → Grafana.

| Componente | Função |
|---|---|
| Orion-LD | Gerenciamento do contexto em NGSI-LD. |
| Draco | Recebimento de notificações e persistência do histórico. |
| Grafana | Visualização das temperaturas. |
| IoT Agent JSON | GE adicional: tradução das leituras HTTP para NGSI-LD. |
| MongoDB | Armazenamento utilizado pelo Orion-LD e pelo Agent. |
| PostgreSQL | Armazenamento do histórico. |
| Nginx | Disponibilização do contexto JSON-LD para o Agent. |

## Pré-requisitos

- Docker Desktop iniciado com contêineres Linux.
- Docker Compose.
- PowerShell.
- Portas utilizadas pelo projeto disponíveis.

Execute os comandos na pasta que contém `docker-compose.yml`.

As imagens estão fixadas por digest SHA-256, correspondente às imagens utilizadas nos testes.

## Estrutura

```text
Atividade - iot/
├── docker-compose.yml
├── README.md
├── .gitignore
├── entidades/
│   ├── sala01.json
│   ├── atualizacao-temperatura.json
│   ├── assinatura-historico.json
│   ├── servico-iot.json
│   └── sensor-iot.json
├── contextos/
│   └── context.jsonld
├── modelo/
│   └── README.md
├── scripts/
│   ├── cadastrar-projeto.ps1
│   ├── simular-sensor.ps1
│   └── validar-projeto.ps1
└── configuracoes/
    ├── grafana-dashboard.json
    ├── monitoramento-termico.xml
    └── draco/                  # Backup local, ignorado pelo Git
```

## Endereços

| Componente | Endereço |
|---|---|
| Orion-LD | http://localhost:1026 |
| Administração do IoT Agent | http://localhost:4041 |
| Recebimento HTTP do Agent | http://localhost:7896 |
| Draco/NiFi | http://localhost:9090/nifi/ |
| Grafana | http://localhost:3000 |
| PostgreSQL | localhost:5432 |
| MongoDB | localhost:27017 |
| Notificações ao Draco | `http://draco:5050/notify`, na rede Docker |
| Contexto do Agent | `http://context-server/context.jsonld`, na rede Docker |

## Modelo de dados

O modelo personalizado `Room` está documentado em [modelo/README.md](modelo/README.md).

A entidade é `urn:ngsi-ld:Room:sala01`. Sua propriedade `temperature` contém valor numérico, unidade `CEL` e horário da observação nas leituras enviadas pelo Agent.

O modelo não é apresentado como um Smart Data Model oficial. Os endereços `example.org` são identificadores ilustrativos do vocabulário.

## Persistência e inicialização

O Draco utiliza sete volumes externos declarados no Compose. Em um ambiente novo, crie-os antes de iniciar:

```powershell
$volumesDraco = @(
  "iot-draco-conf",
  "iot-draco-content_repository",
  "iot-draco-database_repository",
  "iot-draco-flowfile_repository",
  "iot-draco-provenance_repository",
  "iot-draco-state",
  "iot-draco-logs"
)

foreach ($volume in $volumesDraco) {
  docker volume create $volume
  if ($LASTEXITCODE -ne 0) {
    throw "Falha criando o volume $volume."
  }
}
```

Na instalação demonstrada, os dados dos volumes anteriores foram copiados e comparados. Após recriar o Draco com esses volumes, o fluxo permaneceu disponível e uma nova leitura foi persistida.

Criar volumes vazios não recupera o fluxo. A configuração em um ambiente novo precisa ser realizada separadamente.

Inicialize os serviços:

```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
```

A inicialização não cadastra automaticamente os recursos da aplicação nem configura o Draco e o Grafana.

## Configuração do Draco

O arquivo `configuracoes/monitoramento-termico.xml` contém um template com:

- `ListenHTTP`.
- `NGSIToPostgreSQL`.
- Serviço `DBCPConnectionPool`.
- Conexão de recebimento.
- Funnel e conexão para `failure` e `retry`.

O XML foi inspecionado e os campos de senha estão vazios. A importação e execução em um ambiente novo ainda precisam ser testadas.

### Uso do template

Na interface NiFi, abra a gestão de Templates, envie o XML e insira o template no grupo escolhido.

Antes de iniciar:

1. Confira as propriedades dos processadores.
2. Configure a senha do serviço PostgreSQL.
3. Habilite o serviço.
4. Inicie os processadores.

Uma cópia de teste do fluxo deve permanecer parada enquanto o fluxo principal estiver usando a porta `5050`.

### Configuração manual equivalente

Configure `ListenHTTP`:

| Propriedade | Valor |
|---|---|
| Base Path | `notify` |
| Listening Port | `5050` |
| HTTP Headers to receive | `.*` |

Configure `NGSIToPostgreSQL`:

| Propriedade | Valor |
|---|---|
| NGSI Version | `ld` |
| Data Model | `db-by-entity` |
| Attribute Persistence | `row` |
| Default Service | `test` |
| Default Service Path | `/path` |
| Enable Encoding | `true` |
| Enable Lowercase | `true` |
| Batch Size | `1` |

Configure e habilite `DBCPConnectionPool`:

| Propriedade | Valor |
|---|---|
| Database Connection URL | `jdbc:postgresql://postgres:5432/fiware_data` |
| Database Driver Class Name | `org.postgresql.Driver` |
| Database Driver Location | `/opt/nifi/nifi-current/drivers/postgresql-42.2.4.jar` |
| Database User | `draco_user` |
| Password | Valor definido no Compose |
| Validation query | `SELECT 1` |

Associe o serviço ao processador. Conecte `success` de `ListenHTTP` ao `NGSIToPostgreSQL`.

No `NGSIToPostgreSQL`, termine automaticamente apenas `success`. Conecte `failure` e `retry` a um Funnel sem saída.

### Tratamento de falhas

Os registros encaminhados a `failure` ou `retry` podem permanecer na fila para análise e reprocessamento manual.

Não há repetição automática. A retenção diante de uma falha ainda precisa ser validada por um teste específico.

## Cadastro da aplicação

Com os serviços disponíveis e o Draco configurado:

```powershell
.\scripts\cadastrar-projeto.ps1
```

O script lê os JSONs em `entidades` e consulta os cadastros antes de criar:

1. Sala no Orion-LD.
2. Serviço no IoT Agent.
3. Dispositivo no IoT Agent.
4. Assinatura do histórico no Orion-LD.

Os recursos existentes são preservados. O script verifica a associação, a chave, o transporte e a tradução principal do sensor existente. Diferenças detectadas interrompem a execução.

O espaço de dados utilizado é `monitoramento`, com service path `/` no Agent.

O dispositivo `sensor-sala01-http` usa a chave de demonstração `sala01-demo` e traduz `t` para `temperature`.

A assinatura encaminha alterações para `http://draco:5050/notify`.

O caminho com os quatro registros existentes foi executado com sucesso. O cadastro em ambiente vazio ainda não foi testado. O script não configura o Draco nem envia leituras.

## Leitura individual

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:7896/iot/json?k=sala01-demo&i=sensor-sala01-http" `
  -ContentType "application/json" `
  -Body '{"t":34}'
```

Consulte a sala:

```powershell
Invoke-RestMethod `
  -Uri "http://localhost:1026/ngsi-ld/v1/entities/urn:ngsi-ld:Room:sala01" `
  -Headers @{
    "Accept" = "application/ld+json"
    "NGSILD-Tenant" = "monitoramento"
  } |
  ConvertTo-Json -Depth 15
```

## Simulação automática

```powershell
.\scripts\simular-sensor.ps1
```

O script envia nove leituras, com intervalo padrão de dez segundos:

28 → 29 → 30 → 32 → 34 → 33 → 31 → 29 → 28 °C.

Para alterar o intervalo e repetir:

```powershell
.\scripts\simular-sensor.ps1 -IntervaloSegundos 15 -Ciclos 2
```

Para interromper, pressione `Ctrl+C`.

As nove leituras foram confirmadas no PostgreSQL e visualizadas no Grafana.

## Validação

```powershell
.\scripts\validar-projeto.ps1
```

O script consulta:

- Versão do Orion-LD.
- Informações do IoT Agent.
- Dispositivo utilizado.
- Estado atual da sala.
- Assinatura do histórico.
- Disponibilidade do PostgreSQL.
- Últimas nove leituras.

A execução foi concluída sem erros na instalação demonstrada. O script apresenta informações para conferência e não verifica as filas do Draco nem o painel do Grafana.

Uma notificação HTTP bem-sucedida não comprova a gravação no banco. Confira também as linhas persistidas.

## Histórico no PostgreSQL

O histórico demonstrado utiliza a tabela:

```text
test.urnx003angsix002dldx003aroomx003asala01
```

Consulta direta:

```powershell
docker exec postgres-db psql -U draco_user -d fiware_data -v ON_ERROR_STOP=1 -P pager=off -c "SELECT recvtime, temperature, temperature_observedat FROM test.urnx003angsix002dldx003aroomx003asala01 ORDER BY NULLIF(temperature_observedat, '')::timestamptz DESC NULLS LAST LIMIT 9;"
```

Nos testes iniciais, a tabela já existia sem a coluna de observação. Foi aplicado:

```powershell
docker exec postgres-db psql -U draco_user -d fiware_data -v ON_ERROR_STOP=1 -c "ALTER TABLE test.urnx003angsix002dldx003aroomx003asala01 ADD COLUMN IF NOT EXISTS temperature_observedat text;"
```

Esse ajuste se aplica à tabela existente. Uma tabela criada a partir de notificações com `observedAt` pode já conter a coluna.

## Grafana

Configure uma fonte PostgreSQL:

| Configuração | Valor |
|---|---|
| Host | `postgres:5432` |
| Banco | `fiware_data` |
| Usuário | `draco_user` |
| Senha | Valor definido no Compose |
| TLS/SSL | Desabilitado na demonstração local |

O dashboard exportado está em `configuracoes/grafana-dashboard.json`. Ele utiliza a estrutura `apiVersion`, `kind`, `metadata` e `spec`.

Ao importar em outro ambiente, associe o painel à fonte PostgreSQL. Essa importação ainda não foi testada em ambiente novo.

Para configurar manualmente, use visualização e formato **Time series**, unidade **Celsius** e esta consulta:

```sql
WITH leituras AS (
  SELECT
    COALESCE(
      NULLIF(temperature_observedat, '')::timestamptz,
      to_timestamp(
        recvtime,
        'MM/DD/YYYY HH24:MI:SS'
      )::timestamp AT TIME ZONE 'UTC'
    ) AS instante,
    temperature::double precision AS temperatura
  FROM test.urnx003angsix002dldx003aroomx003asala01
)
SELECT
  instante AS "time",
  temperatura AS "Temperatura"
FROM leituras
WHERE $__timeFilter(instante)
ORDER BY instante;
```

A consulta usa o horário da observação nas novas leituras e o horário de recebimento interpretado como UTC nas antigas.

O dashboard é **Monitoramento térmico.**, com o painel **Temperatura da sala 01.**

Configure atualização de dez segundos. Para visualizar a simulação, selecione um período que inclua sua execução.

As linhas conectam amostras registradas; não representam medições contínuas entre os pontos.

## Backup e publicação

O backup completo do NiFi está em `configuracoes/draco/` e é ignorado pelo Git. Ele contém configurações locais e deve permanecer separado dos arquivos destinados à publicação.

O template XML permite compartilhar a estrutura do fluxo sem publicar esse backup completo. A senha do PostgreSQL precisa ser configurada após importar.

As credenciais e a chave utilizadas pelo projeto são destinadas à demonstração local.

## Resultados comprovados

- Tradução de leituras pelo IoT Agent JSON.
- Atualização da sala no Orion-LD.
- Notificações recebidas pelo Draco.
- Temperatura e horário da observação persistidos no PostgreSQL.
- Histórico visualizado no Grafana.
- Continuidade após recriar o Draco com volumes declarados.
- Sequência automática de nove leituras registrada e visualizada.
- Script de validação executado sem erros.
- Script de cadastro preservando os quatro registros existentes.

## Limitações

- Sensor físico e alertas ainda não implementados.
- Reprocessamento de falhas manual.
- Retenção de falhas sem teste específico.
- Cadastro em ambiente vazio ainda não testado.
- Instalação completa, importação do template e importação do dashboard em ambiente novo ainda não validadas.

## Interrupção e retomada

Para parar preservando os contêineres e volumes:

```powershell
docker compose stop
```

Para iniciar novamente os contêineres existentes:

```powershell
docker compose start
```

Evite remover volumes enquanto precisar preservar o histórico e as configurações.