# Demonstração

1. Execute `bash executar.sh iniciar`.
2. Em outro terminal, execute `bash executar.sh mapa`. Abra **http://127.0.0.1:53190/** e cole a saída de `bash executar.sh token`.
3. Selecione **UBS Alecrim**. Ela tem o refrigerador `REF_001` e 35 doses simuladas de febre amarela. Use a grade local quando os tiles estiverem indisponíveis. Em Bairro Nordeste, o mapa indica ausência de dados de refrigerador.
4. Execute `bash executar.sh medir 5.851` e `bash executar.sh medir 6.123`. O comando verifica a atualização do Orion, o envio pelo Draco, a persistência no PostgreSQL e a leitura pelo datasource do Grafana.
5. Acesse **http://127.0.0.1:53101/** com o usuário `admin` e o valor local de `IOT_GRAFANA_SENHA`. Abra o painel **Histórico acadêmico de refrigeradores**.
6. Use `bash executar.sh seguranca` para verificar as respostas HTTP do gateway local.

## Histórico e Qwen opcional

Informe um intervalo UTC que inclua as medições. A consulta usa o intervalo `[início, fim)` e retorna até 500 linhas.

```bash
bash executar.sh ia 2026-01-01T00:00:00Z 2027-01-01T00:00:00Z --somente-historico
```

Para sintetizar o mesmo intervalo com Qwen2.5 1.5B em CPU, reserve espaço em disco e memória para os pesos, baixe-os do registro Ollama com verificação de hash e obtenha a imagem referenciada em `inteligencia-artificial/consultar.sh` se necessário.

```bash
python3 inteligencia-artificial/baixar-pesos.py modelos/ollama
bash executar.sh ia 2026-01-01T00:00:00Z 2027-01-01T00:00:00Z
```

O Ollama escuta em loopback e o contêiner de consulta termina ao final. O Python calcula as estatísticas e o modelo seleciona destaques, sem interpretação clínica. Confira origem e termos da distribuição na [ficha do modelo Qwen](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) e no [registro Ollama](https://ollama.com/library/qwen2.5:1.5b).

## Testes sem serviços

```bash
bash executar.sh testar
```

Os testes usam Python, Bash e Node.js. Eles verificam cadastro, configuração, contratos do mapa, consulta histórica e a sintaxe dos arquivos, sem executar a composição ou baixar pesos.
