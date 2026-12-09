# Modelagem NGSI-LD e problema social

Material de apoio para a apresentação de Iago e Ana em 08/12/2026.

## Problema, objetivos e escopo

Quem procura vacinação precisa saber onde fica a unidade e se vale a pena se deslocar até ela. Para a equipe da UBS, a disponibilidade de doses e o acompanhamento da temperatura dos refrigeradores são informações complementares. A primeira ajuda a planejar o atendimento. A segunda ajuda a sinalizar situações que exigem verificação da conservação. A demonstração explora como integrar essas informações em um cadastro consultável por unidade. Os benefícios são objetivos do projeto acadêmico e seu impacto social ainda não foi medido.

O mapa reúne 20 unidades de Natal e exibe, quando cadastrados, estoques e refrigeradores da unidade selecionada. As posições vêm de referências publicadas pela Prefeitura. Estoques, sensores e medições da demonstração são acadêmicos. A ingestão e a consulta histórica demonstradas se concentram em `REF_001`. O protótipo fica restrito à visualização e à análise acadêmica, sem integração com o estoque oficial, monitoramento clínico em produção, registro individual de vacinação ou decisão automática sobre aproveitamento de doses. O mapa usa Leaflet e cartografia OpenStreetMap com atribuição. A origem e a precisão dos pontos constam em `aplicacao/dados-academicos/fontes-localizacoes.json`. [Portal municipal de vacinação](https://vacina.natal.rn.gov.br/pages/locais)

## Entidades, atributos e relações

| Entidade | Quantidade | Campos e papel |
| --- | ---: | --- |
| `UBS` | 20 | `nome`, `municipio` e `dadosSimulados` como `Property`. `location` como `GeoProperty` com `Point` GeoJSON em ordem longitude, latitude. |
| `Refrigerador` | 10 | `ubs` como `Relationship`. `sensor`, `temperature`, `umidade`, `status` e `dadosSimulados` como `Property`. `temperature` usa `unitCode: CEL` e a atualização demonstrada acrescenta `observedAt`. |
| `VaccineStock` | 69 | `ubs` como `Relationship`. `vacina`, `codigoVacina`, `quantidadeDisponivel`, `status`, `ultimaAtualizacao` e `dadosSimulados` como `Property`. Uma entidade descreve um estoque de vacina de uma unidade. |

No cadastro plano, `ubsId` referencia o identificador de origem. O gerador o converte em `ubs.object` com a URN completa da unidade e normaliza `temperatura` para `temperature`. Cada refrigerador e cada estoque tem exatamente uma UBS no lote. Uma UBS pode ter zero ou vários registros de cada tipo. Cinco UBS têm refrigerador cadastrado e dezoito têm estoque cadastrado. Os dois modelos se encontram pela UBS, sem vínculo direto entre estoque e refrigerador. `sensor` guarda um literal. A unidade pode ser consultada por tipo ou identificada por sua URN estável. O contexto core dá significado a termos como `Property`, `Relationship` e `GeoProperty`, e o contexto do lote associa os tipos e termos da aplicação a IRIs. [ETSI GS CIM 009, seções 4 e 5](https://cim.etsi.org/NGSI-LD/official/front-page.html)

## Exemplos gerados a partir do cadastro

Os três objetos abaixo são saídas integrais de `aplicacao/dados-academicos/preparar-cadastro.py`. Os dois `ubs.object` apontam para `urn:ngsi-ld:UBS:UBS_ALECRIM`. A temperatura de 4,5 °C é o valor inicial da entidade no cadastro.

### UBS

```json
{
  "id": "urn:ngsi-ld:UBS:UBS_ALECRIM",
  "type": "UBS",
  "nome": {
    "type": "Property",
    "value": "UBS Alecrim"
  },
  "municipio": {
    "type": "Property",
    "value": "Natal"
  },
  "location": {
    "type": "GeoProperty",
    "value": {
      "type": "Point",
      "coordinates": [
        -35.2151367,
        -5.7938763
      ]
    }
  },
  "dadosSimulados": {
    "type": "Property",
    "value": true
  },
  "@context": [
    "https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld",
    {
      "UBS": "https://example.org/iot/UBS",
      "nome": "https://example.org/iot/nome",
      "municipio": "https://example.org/iot/municipio",
      "dadosSimulados": "https://example.org/iot/dadosSimulados"
    }
  ]
}
```

### Refrigerador

```json
{
  "id": "urn:ngsi-ld:Refrigerador:REF_001",
  "type": "Refrigerador",
  "ubs": {
    "type": "Relationship",
    "object": "urn:ngsi-ld:UBS:UBS_ALECRIM"
  },
  "sensor": {
    "type": "Property",
    "value": "SENSOR_001"
  },
  "temperature": {
    "type": "Property",
    "value": 4.5,
    "unitCode": "CEL"
  },
  "umidade": {
    "type": "Property",
    "value": 48
  },
  "status": {
    "type": "Property",
    "value": "normal"
  },
  "dadosSimulados": {
    "type": "Property",
    "value": true
  },
  "@context": [
    "https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld",
    {
      "Refrigerador": "https://example.org/iot/Refrigerador",
      "ubs": "https://example.org/iot/ubs",
      "sensor": "https://example.org/iot/sensor",
      "temperature": "https://example.org/iot/temperature",
      "umidade": "https://example.org/iot/umidade",
      "dadosSimulados": "https://example.org/iot/dadosSimulados"
    }
  ]
}
```

### VaccineStock

```json
{
  "id": "urn:ngsi-ld:VaccineStock:ESTOQUE_ALECRIM_FA",
  "type": "VaccineStock",
  "ubs": {
    "type": "Relationship",
    "object": "urn:ngsi-ld:UBS:UBS_ALECRIM"
  },
  "vacina": {
    "type": "Property",
    "value": "Febre Amarela"
  },
  "codigoVacina": {
    "type": "Property",
    "value": "FA"
  },
  "quantidadeDisponivel": {
    "type": "Property",
    "value": 35
  },
  "status": {
    "type": "Property",
    "value": "disponivel"
  },
  "ultimaAtualizacao": {
    "type": "Property",
    "value": "2026-11-19T10:30:00-03:00"
  },
  "dadosSimulados": {
    "type": "Property",
    "value": true
  },
  "@context": [
    "https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld",
    {
      "VaccineStock": "https://example.org/iot/VaccineStock",
      "ubs": "https://example.org/iot/ubs",
      "vacina": "https://example.org/iot/vacina",
      "codigoVacina": "https://example.org/iot/codigoVacina",
      "quantidadeDisponivel": "https://example.org/iot/quantidadeDisponivel",
      "ultimaAtualizacao": "https://example.org/iot/ultimaAtualizacao",
      "dadosSimulados": "https://example.org/iot/dadosSimulados"
    }
  ]
}
```

## Contrato de contexto e histórico

O atributo `status` usa o termo do contexto NGSI-LD da ETSI. O status cadastral permanece independente da classificação térmica calculada pelo mapa. O contexto servido ao IoT Agent declara `Refrigerador` e `temperature`. Na atualização do sensor, a propriedade `temperature` incorpora `observedAt`. O campo `ultimaAtualizacao` do estoque é o valor textual de uma propriedade.

Os exemplos representam dados acadêmicos. Os registros completos são gerados por `python3 aplicacao/dados-academicos/preparar-cadastro.py`. O [roteiro de demonstração](../docs/demonstracao.md) descreve como reproduzir o cadastro e medir o fluxo.
