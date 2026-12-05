# Hardware / Ollama probe
$ErrorActionPreference = "Continue"

Write-Host "=== SYSTEM ==="
Get-CimInstance Win32_ComputerSystem |
    Select-Object Manufacturer, Model,
    @{N='RAM_GB';E={[math]::Round($_.TotalPhysicalMemory/1GB,2)}} |
    Format-List

Write-Host "=== CPU ==="
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors | Format-List

Write-Host "=== DISPLAY ==="
Get-PnpDevice -Class Display -ErrorAction SilentlyContinue |
    Format-Table Status, FriendlyName -AutoSize
Get-CimInstance Win32_VideoController |
    Select-Object Name, AdapterRAM, DriverVersion | Format-List

Write-Host "=== NVIDIA-SMI ==="
$smiCandidates = @(
    "$env:SystemRoot\System32\nvidia-smi.exe",
    "C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"
)
$smi = $smiCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($smi) {
    & $smi --query-gpu=name,memory.total,memory.used,utilization.gpu --format=csv
    & $smi
} else {
    Write-Host "nvidia-smi NOT FOUND (no NVIDIA driver / GPU detected)"
}

Write-Host "=== OLLAMA ==="
$ollamaCandidates = @(
    "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe",
    "$env:ProgramFiles\Ollama\ollama.exe"
)
$ollama = $ollamaCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $ollama) {
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) { $ollama = $cmd.Source }
}

if ($ollama) {
    Write-Host "path: $ollama"
    & $ollama --version
    & $ollama list
    & $ollama ps
} else {
    Write-Host "ollama NOT FOUND"
}
