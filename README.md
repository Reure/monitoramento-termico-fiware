# IoT-UBS · Monitoramento térmico com FIWARE

Projeto acadêmico de Iago e Ana para visualizar Unidades Básicas de Saúde, estoques e refrigeradores e acompanhar a série temporal de um refrigerador demonstrativo.

```mermaid
flowchart LR
  Sensor[Sensor HTTP simulado] --> Agent[IoT Agent JSON]
  Agent --> Orion[Orion-LD]
  Orion -->|Assinatura NGSI-LD| Draco
  Draco --> PostgreSQL
  PostgreSQL --> Grafana
  Navegador --> Mapa[Mapa Leaflet]
  Mapa --> Nginx
  Nginx --> Orion
  PostgreSQL --> CLI[Consulta histórica]
  CLI --> Qwen[Qwen opcional]
```

O mapa reúne 20 UBS, 69 estoques e 10 refrigeradores. A operação e as leituras são simuladas. Nomes e posições das UBS vêm do catálogo acadêmico em [dados acadêmicos](aplicacao/dados-academicos/fontes-localizacoes.json), que documenta as referências públicas consultadas. O mapa inclui uma grade que funciona sem os tiles do OpenStreetMap.

## Começar

Com Bash, Python 3.11+, OpenSSL e Docker Compose 2.24.4+, gere uma configuração local, tenha as imagens do Compose disponíveis e suba a demonstração.

```bash
bash executar.sh configurar
bash executar.sh iniciar
```

Veja [instalação e configuração](docs/instalacao.md) para obter as imagens e configurar portas. O [roteiro da demo](docs/demonstracao.md) cobre o mapa, Grafana, testes e a consulta opcional com Qwen.

## Estrutura

- [aplicacao/](aplicacao/) contém infraestrutura, mapa, scripts e exemplos sintéticos.
- [inteligencia-artificial/](inteligencia-artificial/) contém a consulta com Ollama e o download opcional dos pesos.
- [apresentacao/](apresentacao/) descreve a modelagem NGSI-LD.
- [tests/](tests/) contém os contratos exercitados pela CI offline.

A série temporal cobre `REF_001`. O mapa destaca valores fora de 2–8 °C. O comando de medição aceita somente 3–7 °C para a demonstração de leituras normais. Estoque zero e ausência de informação têm significados distintos. A demonstração usa HTTP e credenciais locais, opera em loopback e fica restrita ao uso acadêmico. Foram preservados os créditos e a [licença do Leaflet](aplicacao/mapa-ubs/bibliotecas/LICENCA-Leaflet.txt). O MVP Room/sala01, os scripts PowerShell e as antigas capturas permanecem no histórico Git.
