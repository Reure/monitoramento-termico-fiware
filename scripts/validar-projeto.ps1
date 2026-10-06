$ErrorActionPreference = "Stop"

$headersOrion = @{
  "Accept" = "application/ld+json"
  "NGSILD-Tenant" = "monitoramento"
}

$headersIoT = @{
  "fiware-service" = "monitoramento"
  "fiware-servicepath" = "/"
}

Write-Host "`n=== Orion-LD ==="
Invoke-RestMethod `
  -Uri "http://localhost:1026/version" `
  -TimeoutSec 15 |
  ConvertTo-Json -Depth 5

Write-Host "`n=== IoT Agent ==="
Invoke-RestMethod `
  -Uri "http://localhost:4041/iot/about" `
  -TimeoutSec 15 |
  ConvertTo-Json -Depth 5

Write-Host "`n=== Dispositivo utilizado ==="
$cadastro = Invoke-RestMethod `
  -Uri "http://localhost:4041/iot/devices" `
  -Headers $headersIoT `
  -TimeoutSec 15

$dispositivo = @(
  $cadastro.devices | Where-Object {
    $_.device_id -eq "sensor-sala01-http"
  }
)

if ($dispositivo.Count -ne 1) {
  throw "Esperado um cadastro do sensor-sala01-http; encontrados: $($dispositivo.Count)."
}

$dispositivo | ConvertTo-Json -Depth 15

Write-Host "`n=== Estado atual da sala ==="
Invoke-RestMethod `
  -Uri "http://localhost:1026/ngsi-ld/v1/entities/urn:ngsi-ld:Room:sala01" `
  -Headers $headersOrion `
  -TimeoutSec 15 |
  ConvertTo-Json -Depth 15

Write-Host "`n=== Assinatura do historico ==="
Invoke-RestMethod `
  -Uri "http://localhost:1026/ngsi-ld/v1/subscriptions/urn:ngsi-ld:Subscription:historico-sala01" `
  -Headers $headersOrion `
  -TimeoutSec 15 |
  ConvertTo-Json -Depth 15

Write-Host "`n=== PostgreSQL ==="
docker exec postgres-db pg_isready -U draco_user -d fiware_data

if ($LASTEXITCODE -ne 0) {
  throw "PostgreSQL indisponivel."
}

Write-Host "`n=== Ultimas leituras ==="
$sql = @"
SELECT recvtime, temperature, temperature_observedat
FROM test.urnx003angsix002dldx003aroomx003asala01
ORDER BY NULLIF(temperature_observedat, '')::timestamptz DESC NULLS LAST
LIMIT 9;
"@

docker exec postgres-db psql `
  -U draco_user `
  -d fiware_data `
  -v ON_ERROR_STOP=1 `
  -P pager=off `
  -c $sql

if ($LASTEXITCODE -ne 0) {
  throw "Falha consultando o historico."
}

Write-Host "`nConsultas concluidas. Confira os valores e o estado da assinatura acima."
Write-Host "Este script nao verifica as filas do Draco nem o painel do Grafana."