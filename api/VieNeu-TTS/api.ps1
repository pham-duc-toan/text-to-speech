param(
    [Parameter(Position=0)]
    [ValidateSet("up", "up-gpu", "down", "logs", "help")]
    [string]$Command = "help"
)

$compose = "api/VieNeu-TTS/docker-compose.yml"
$envFile = "api/VieNeu-TTS/.env"
$envExample = "api/VieNeu-TTS/.env.example"

# Auto-create .env
if (!(Test-Path $envFile) -and (Test-Path $envExample)) {
    Copy-Item $envExample $envFile
    Write-Host "Created $envFile from .env.example"
}

switch ($Command) {
    "up"     { docker compose -f $compose --profile cpu up --build -d }
    "up-gpu" { docker compose -f $compose --profile gpu up --build -d }
    "down"   { docker compose -f $compose --profile cpu --profile gpu down }
    "logs"   {
        try   { docker logs vieneu-api-cpu -f }
        catch { docker logs vieneu-api-gpu -f }
    }
    "help"   {
        Write-Host ""
        Write-Host "Usage: .\api\VieNeu-TTS\api.ps1 <command>"
        Write-Host ""
        Write-Host "  up       Start API (CPU)"
        Write-Host "  up-gpu   Start API (GPU)"
        Write-Host "  down     Stop API"
        Write-Host "  logs     Tail logs"
        Write-Host ""
    }
}
