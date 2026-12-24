# Start SillyTavern UI (Ollama local backend removed — see commented block below)
$ErrorActionPreference = "Continue"
$root = "c:\generate_chat"
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")

# Write-Host "== Ollama =="
# $ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
# if (-not (Test-Path $ollama)) { $ollama = "ollama" }
# & $ollama list
# Write-Host "Model target: rp-gemma (Gemma 3 4B, ctx 2048)"

Write-Host "== SillyTavern =="
$st = Join-Path $root "SillyTavern"
if (-not (Test-Path $st)) {
  Write-Host "SillyTavern not found. Clone officially:"
  Write-Host "  git clone https://github.com/SillyTavern/SillyTavern.git `"$st`""
  exit 1
}
Set-Location $st
if (-not (Test-Path ".\node_modules")) {
  npm install --no-fund --no-audit
}
Write-Host "Open http://127.0.0.1:8000/"
# API was: Text Completion -> Ollama -> rp-gemma
Write-Host "Character: Aria"
node server.js