# Data Model: Room

## Objetivo

O modelo representa uma sala monitorada e sua temperatura atual. No MVP, essa informação permite acompanhar as condições térmicas de ambientes institucionais e consultar o histórico das leituras.

## Escolha do modelo

Foi utilizado um modelo personalizado, denominado `Room`, representado em NGSI-LD. Essa escolha mantém a estrutura adequada ao escopo do protótipo: identificar uma sala e registrar sua temperatura, unidade e horário da observação.

O modelo não é apresentado como um Smart Data Model oficial. Os termos `Room` e `temperature` são definidos pelo contexto JSON-LD do projeto. Os endereços no domínio `example.org` são identificadores ilustrativos de vocabulário.

## Campos

| Campo | Representação | Descrição |
|---|---|---|
| `id` | URI | Identificador único da sala: `urn:ngsi-ld:Room:sala01`. |
| `type` | Termo definido no contexto | Tipo da entidade: `Room`. |
| `temperature` | `Property` | Propriedade que representa a temperatura da sala. |
| `temperature.value` | Número | Valor da temperatura em graus Celsius. |
| `temperature.unitCode` | Texto | Código `CEL`, utilizado para indicar Celsius. |
| `temperature.observedAt` | Data e hora | Instante da observação, acrescentado pelo IoT Agent às leituras simuladas. |
| `@context` | Contexto JSON-LD | Define o significado dos termos e utiliza o contexto central NGSI-LD. |

## Integração com o sensor simulado

O dispositivo utilizado é `sensor-sala01-http`. Ele envia um objeto JSON com o campo `t` por HTTP ao IoT Agent JSON.

O cadastro do dispositivo associa `t` à propriedade `temperature` da entidade `urn:ngsi-ld:Room:sala01`. O Agent encaminha a atualização ao Orion-LD no espaço de dados `monitoramento`.

A leitura de 33 °C foi validada no fluxo:

Sensor simulado → IoT Agent JSON → Orion-LD → Draco → PostgreSQL → Grafana.

## Histórico

O Orion-LD mantém o estado atual da entidade. O Draco recebe notificações de alterações e grava as leituras no PostgreSQL.

No histórico, `recvtime` indica o horário de recebimento registrado pelo Draco, enquanto `temperature_observedat` armazena o horário da observação enviado pelo Agent.

## Arquivos relacionados

- `../entidades/sala01.json`: entidade inicial da sala.
- `../entidades/sensor-iot.json`: cadastro e tradução dos campos do sensor.
- `../entidades/servico-iot.json`: configuração do serviço de recebimento.
- `../entidades/assinatura-historico.json`: assinatura de alterações da temperatura.
- `../contextos/context.jsonld`: definição dos termos utilizados pelo modelo.

## Limites do MVP

As leituras demonstradas foram simuladas por comandos HTTP. A integração com um sensor físico e a implementação de alertas ficam como possibilidades de evolução.