$ErrorActionPreference = "Stop"
$py = "C:\Users\emili\AppData\Local\Python\bin\python.exe"
if (-not (Test-Path $py)) {
  $py = "python"
}
Write-Host "Starting Personal Health Planner API at http://127.0.0.1:8000 ..."
Write-Host "Interactive REST docs: http://127.0.0.1:8000/docs"
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
