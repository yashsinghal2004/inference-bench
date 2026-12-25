# Remaining corrected measurements and diagnostics. Plug into mains, close other apps (about
# 4 GB of free RAM), start Docker Desktop, then run from the project root in your own
# PowerShell window:
#   powershell -ExecutionPolicy Bypass -File scripts\run_v3.ps1
# About 2.5 hours. Each step writes a new folder under results\ and nothing is overwritten.
# Steps are independent: to redo one, run its command alone.
$ErrorActionPreference = "Continue"
$ib = ".\.venv\Scripts\ib.exe"
$py = ".\.venv\Scripts\python.exe"
& $ib schedule-audit (Get-ChildItem configs\suites\*-v3.yaml).FullName
if ($LASTEXITCODE -ne 0) { throw "schedule audit failed; nothing was run" }
$failed = @()
function Invoke-Step($name, [scriptblock]$action) {
    Write-Host "=== $name $(Get-Date -Format T)"
    & $action
    if ($LASTEXITCODE -ne 0) { $script:failed += $name }
    & $ib down | Out-Null
}
foreach ($suite in "gpu-low-v3", "gpu-confirm-v3", "cpu-core-v3", "cpu-confirm-v3") {
    Invoke-Step $suite { & $ib bench "configs/suites/$suite.yaml" }
}
Invoke-Step "cross-check" { & $py scripts\cross_check.py }
Invoke-Step "batching-diagnosis" { & $py scripts\diagnose_batching.py }
Invoke-Step "int8-diagnosis" { & $py scripts\diagnose_int8.py }
if ($failed) { Write-Host "Steps with errors (send these to Claude): $($failed -join ', ')" }
& $py scripts\compare.py
Write-Host "Done. Ask Claude to analyze the new folders in results\."
