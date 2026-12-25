# Remaining GPU experiments. Run from the project root in your own PowerShell window.
#   powershell -ExecutionPolicy Bypass -File scripts\run_gpu.ps1
# Takes roughly 1.5-2 hours. Each suite checks memory itself. Close browsers and other builds.
param([string[]]$Suites = @("gpu-native", "gpu-core", "gpu-prefix", "gpu-quant"))
$ErrorActionPreference = "Stop"
$ib = ".\.venv\Scripts\ib.exe"
$free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
if ($free -lt 0.8) { throw ("Only {0:N1} GB RAM free on Windows; close something first." -f $free) }
try {
    foreach ($suite in $Suites) {
        if ($suite -eq "gpu-quant") {
            docker build -f ops/Dockerfile.quant -t inference-bench/vllm-quant:0.35.0 ops
            if ($LASTEXITCODE -ne 0) { throw "quantization image build failed" }
        }
        & $ib bench "configs/suites/$suite.yaml"
        if ($LASTEXITCODE -ne 0) { Write-Warning "$suite reported failures; see its events.json" }
    }
}
finally {
    & $ib down
}
