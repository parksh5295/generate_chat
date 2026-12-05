# Pull models and create character Modelfiles
$ErrorActionPreference = "Stop"

function Resolve-Ollama {
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe",
        "$env:ProgramFiles\Ollama\ollama.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    throw "ollama.exe not found. Install Ollama first."
}

$ollama = Resolve-Ollama
Write-Host "Using: $ollama"
& $ollama --version

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "`n[1/4] Pull ministral-3:8b"
& $ollama pull ministral-3:8b

Write-Host "`n[2/4] Pull gemma3:4b"
& $ollama pull gemma3:4b

Write-Host "`n[3/4] Create rp-ministral / rp-gemma"
& $ollama create rp-ministral -f "$root\modelfiles\Modelfile.ministral"
& $ollama create rp-gemma -f "$root\modelfiles\Modelfile.gemma"

Write-Host "`n[4/4] List models"
& $ollama list
& $ollama ps

Write-Host "`nDone. Optional later: ollama pull gemma3:12b"
