param(
  [ValidateRange(1, 3600)]
  [int]$IntervaloSegundos = 10,

  [ValidateRange(1, 100)]
  [int]$Ciclos = 1
)

$ErrorActionPreference = "Stop"

$leituras = @(28, 29, 30, 32, 34, 33, 31, 29, 28)
$url = "http://localhost:7896/iot/json?k=sala01-demo&i=sensor-sala01-http"
$total = $leituras.Count * $Ciclos
$enviadas = 0

for ($ciclo = 1; $ciclo -le $Ciclos; $ciclo++) {
  foreach ($temperatura in $leituras) {
    $corpo = @{ t = $temperatura } | ConvertTo-Json -Compress

    try {
      Invoke-RestMethod -Method Post `
        -Uri $url `
        -ContentType "application/json" `
        -Body $corpo `
        -TimeoutSec 15 | Out-Null
    }
    catch {
      throw "Falha no envio de $temperatura graus: $($_.Exception.Message)"
    }

    $enviadas++
    Write-Host "[$enviadas/$total] Leitura enviada: $temperatura graus Celsius"

    if ($enviadas -lt $total) {
      Start-Sleep -Seconds $IntervaloSegundos
    }
  }
}

Write-Host "Simulação encerrada. Confira o histórico no banco e no Grafana."