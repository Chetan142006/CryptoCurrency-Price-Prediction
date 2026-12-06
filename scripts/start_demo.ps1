param(
    [ValidateRange(1024, 65535)][int]$BackendPort = 8000,
    [ValidateRange(1024, 65535)][int]$FrontendPort = 3000
)
$ErrorActionPreference = "Stop"
if ($BackendPort -eq $FrontendPort) { throw "Backend and frontend ports must differ." }
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot ".venv\Scripts\python.exe"
$frontendPath = Join-Path $projectRoot "frontend"
if (-not (Test-Path -LiteralPath $pythonPath)) { throw "Python environment missing. Follow docs/demo-setup.md." }
if (-not (Test-Path -LiteralPath (Join-Path $projectRoot ".env"))) { throw ".env missing. Follow docs/demo-setup.md." }
if (-not (Test-Path -LiteralPath (Join-Path $frontendPath "node_modules\vite\bin\vite.js"))) { throw "Frontend dependencies missing. Run npm install in frontend." }
foreach ($port in @($BackendPort, $FrontendPort)) {
    $listener = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($listener) { throw "Port $port is already in use. Stop the existing service before starting a new demo." }
}
Push-Location $projectRoot
try {
    & $pythonPath -c "from backend.app.core.settings import Settings; from sqlalchemy import create_engine,text; e=create_engine(Settings.from_environment().database_url,connect_args={'connect_timeout':5}); c=e.connect(); c.execute(text('select 1')); c.close(); print('Database connection OK')"
    if ($LASTEXITCODE -ne 0) { throw "Database check failed. Start PostgreSQL and verify .env." }
    $backend = Start-Process -FilePath $pythonPath -ArgumentList @("-m","uvicorn","backend.app.main:app","--host","localhost","--port","$BackendPort") -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru
    $node = (Get-Command node -ErrorAction Stop).Source
    $vite = Join-Path $frontendPath "node_modules\vite\bin\vite.js"
    $viteArgs = @("`"$vite`"","--host","localhost","--port","$FrontendPort","--strictPort")
    if ($FrontendPort -ne 3000) { $viteArgs += "--bypass-lock" }
    $frontend = Start-Process -FilePath $node -ArgumentList $viteArgs -WorkingDirectory $frontendPath -WindowStyle Hidden -PassThru
    Write-Host "Backend PID: $($backend.Id); frontend PID: $($frontend.Id)"
    Write-Host "Open http://localhost:$FrontendPort. Stop these processes by their PIDs when finished."
    if ($BackendPort -ne 8000 -or $FrontendPort -ne 3000) { Write-Host "Custom ports need matching VITE_API_URL and FRONTEND_ORIGIN settings." }
    Write-Host "Startup is asynchronous; check /health and the frontend if the page does not load."
} finally { Pop-Location }
