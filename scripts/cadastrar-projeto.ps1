$ErrorActionPreference = "Stop"
$raizProjeto = Split-Path -Parent $PSScriptRoot

$headersOrion = @{
  "Accept" = "application/ld+json"
  "NGSILD-Tenant" = "monitoramento"
}

$headersIoT = @{
  "fiware-service" = "monitoramento"
  "fiware-servicepath" = "/"
}

function Ler-Json {
  param([string]$NomeArquivo)

  $caminho = Join-Path $raizProjeto "entidades\$NomeArquivo"
  $texto = Get-Content -Raw -Encoding UTF8 -LiteralPath $caminho
  $null = $texto | ConvertFrom-Json
  return $texto
}

function Consultar-Opcional {
  param(
    [string]$Url,
    [hashtable]$Headers
  )

  try {
    return Invoke-RestMethod `
      -Uri $Url `
      -Headers $Headers `
      -TimeoutSec 15
  }
  catch {
    $resposta = $_.Exception.Response

    if ($null -ne $resposta -and
        [int]$resposta.StatusCode -eq 404) {
      return $null
    }

    throw
  }
}

function Enviar-Cadastro {
  param(
    [string]$Url,
    [hashtable]$Headers,
    [string]$TipoConteudo,
    [string]$Corpo
  )

  Invoke-RestMethod -Method Post `
    -Uri $Url `
    -Headers $Headers `
    -ContentType $TipoConteudo `
    -Body ([System.Text.Encoding]::UTF8.GetBytes($Corpo)) `
    -TimeoutSec 15 | Out-Null
}

# Confere os arquivos antes de realizar qualquer cadastro.
$salaJson = Ler-Json "sala01.json"
$servicoJson = Ler-Json "servico-iot.json"
$sensorJson = Ler-Json "sensor-iot.json"
$assinaturaJson = Ler-Json "assinatura-historico.json"

$salaConfig = $salaJson | ConvertFrom-Json
$servicoConfig = ($servicoJson | ConvertFrom-Json).services[0]
$sensorConfig = ($sensorJson | ConvertFrom-Json).devices[0]
$assinaturaConfig = $assinaturaJson | ConvertFrom-Json

if ($sensorConfig.entity_name -ne $salaConfig.id -or
    $sensorConfig.apikey -ne $servicoConfig.apikey -or
    $servicoConfig.resource -ne "/iot/json") {
  throw "Os arquivos da sala, do servico e do sensor estao inconsistentes."
}

Write-Host "`n=== Sala ==="

$salaUrl = "http://localhost:1026/ngsi-ld/v1/entities/$($salaConfig.id)"
$salaExistente = Consultar-Opcional $salaUrl $headersOrion

if ($null -ne $salaExistente) {
  Write-Host "Sala existente: mantida sem alteracoes."
}
else {
  Enviar-Cadastro `
    "http://localhost:1026/ngsi-ld/v1/entities" `
    $headersOrion `
    "application/ld+json" `
    $salaJson

  Write-Host "Sala cadastrada."
}

Write-Host "`n=== Servico IoT ==="

$grupos = Invoke-RestMethod `
  -Uri "http://localhost:4041/iot/services" `
  -Headers $headersIoT `
  -TimeoutSec 15

$grupoExistente = @(
  $grupos.services | Where-Object {
    $_.apikey -eq $servicoConfig.apikey -and
    $_.resource -eq $servicoConfig.resource
  }
)

if ($grupoExistente.Count -gt 0) {
  Write-Host "Servico existente: mantido sem alteracoes."
}
else {
  Enviar-Cadastro `
    "http://localhost:4041/iot/services" `
    $headersIoT `
    "application/json" `
    $servicoJson

  Write-Host "Servico cadastrado."
}

Write-Host "`n=== Sensor ==="

$cadastro = Invoke-RestMethod `
  -Uri "http://localhost:4041/iot/devices" `
  -Headers $headersIoT `
  -TimeoutSec 15

$sensoresExistentes = @(
  $cadastro.devices | Where-Object {
    $_.device_id -eq $sensorConfig.device_id
  }
)

if ($sensoresExistentes.Count -gt 1) {
  throw "Ha mais de um cadastro com o identificador do sensor."
}

if ($sensoresExistentes.Count -eq 1) {
  $existente = $sensoresExistentes[0]

  $traducao = @(
    $existente.attributes | Where-Object {
      $_.object_id -eq "t" -and
      $_.name -eq "temperature"
    }
  )

  if ($existente.entity_name -ne $sensorConfig.entity_name -or
      $existente.apikey -ne $sensorConfig.apikey -or
      $existente.transport -ne "HTTP" -or
      $traducao.Count -ne 1) {
    throw "O sensor existente difere da configuracao esperada. Nenhum cadastro foi substituido."
  }

  Write-Host "Sensor existente e compativel: mantido."
}
else {
  Enviar-Cadastro `
    "http://localhost:4041/iot/devices" `
    $headersIoT `
    "application/json" `
    $sensorJson

  Write-Host "Sensor cadastrado."
}

Write-Host "`n=== Assinatura ==="

$assinaturaUrl = "http://localhost:1026/ngsi-ld/v1/subscriptions/$($assinaturaConfig.id)"
$assinaturaExistente = Consultar-Opcional $assinaturaUrl $headersOrion

if ($null -ne $assinaturaExistente) {
  Write-Host "Assinatura existente: mantida sem alteracoes."
}
else {
  Enviar-Cadastro `
    "http://localhost:1026/ngsi-ld/v1/subscriptions" `
    $headersOrion `
    "application/ld+json" `
    $assinaturaJson

  Write-Host "Assinatura cadastrada."
}

Write-Host "`nCadastro concluido. Execute validar-projeto.ps1 para conferir."