# Work that needs a model loaded. Run from the project root in your own PowerShell window:
#   powershell -ExecutionPolicy Bypass -File scripts\run_remaining.ps1
# About 1.5 hours. Needs Docker Desktop running and about 3 GB of free RAM.
$ErrorActionPreference = "Continue"
$ib = ".\.venv\Scripts\ib.exe"
try {
    foreach ($suite in "cpu-int8", "cpu-confirm", "gpu-confirm") {
        Write-Host "=== $suite $(Get-Date -Format T)"
        & $ib bench "configs/suites/$suite.yaml"
    }
    Write-Host "=== live checks $(Get-Date -Format T)"
    .\.venv\Scripts\python.exe scripts\live_checks.py
}
finally {
    & $ib down
}
Write-Host "Done. Ask Claude to analyze the new folders in results\."
