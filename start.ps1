param(
  [ValidateSet("dev", "pre", "pro")]
  [string]$Env = "dev"
)

$ErrorActionPreference = "Stop"
$py = "C:\Users\emili\AppData\Local\Python\bin\python.exe"
if (-not (Test-Path $py)) {
  $py = "python"
}

$ports = @{ dev = 8000; pre = 8001; pro = 8002 }
$port = $ports[$Env]
$env:PLANNER_ENV = $Env
$env:PLANNER_PORT = "$port"

Write-Host "Running Alembic migrations for environment [$($Env.ToUpper())]..."
& $py -m alembic upgrade head
if ($LASTEXITCODE -ne 0) {
  throw "Alembic migration failed for $Env."
}

Write-Host "Starting Personal Health Planner [$($Env.ToUpper())] at http://127.0.0.1:$port ..."
Write-Host "Interactive REST docs: http://127.0.0.1:$port/docs"
if ($Env -eq "dev") {
  & $py -m uvicorn backend.main:app --host 127.0.0.1 --port $port --reload
} else {
  & $py -m uvicorn backend.main:app --host 127.0.0.1 --port $port
}
