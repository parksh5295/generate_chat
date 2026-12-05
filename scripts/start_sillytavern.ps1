# Start local character chat stack: Ollama (rp-gemma) + SillyTavern
$ErrorActionPreference = "Continue"
$root = "c:\generate_chat"
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")

Write-Host "== Ollama =="
$ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollama)) { $ollama = "ollama" }
& $ollama list
Write-Host "Model target: rp-gemma (Gemma 3 4B, ctx 2048)"

Write-Host "== SillyTavern =="
Set-Location (Join-Path $root "SillyTavern")
if (-not (Test-Path ".\node_modules")) {
  npm install --no-fund --no-audit
}
Write-Host "Open http://127.0.0.1:8000/"
Write-Host "API: Text Completion -> Ollama -> rp-gemma / Character: Seria"
node server.js