# Work that needs a model loaded. Run from the project root in your own PowerShell window:
#   powershell -ExecutionPolicy Bypass -File scripts\run_remaining.ps1
# About 1.5 hours. Needs Docker Desktop running. Close other apps first: about 4 GB of free RAM.
# The last step starts the Compose stack and saves what it answered.
$ErrorActionPreference = "Continue"
$ib = ".\.venv\Scripts\ib.exe"
try {
    foreach ($suite in "cpu-confirm", "gpu-confirm") {
        Write-Host "=== $suite $(Get-Date -Format T)"
        & $ib bench "configs/suites/$suite.yaml"
    }
    Write-Host "=== live checks $(Get-Date -Format T)"
    .\.venv\Scripts\python.exe scripts\live_checks.py
}
finally {
    & $ib down
}
Write-Host "=== compose stack $(Get-Date -Format T)"
& .\scripts\compose_check.ps1
Write-Host "Done. Ask Claude to analyze the new folders in results\."
