# Start the Compose stack once, record what it answered, and take it down.
$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$out = "results\$stamp-compose"
New-Item -ItemType Directory -Force $out | Out-Null
try {
    docker compose up -d --build
    $ready = $false
    foreach ($i in 1..90) {
        try {
            Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8080/health/ready | Out-Null
            $ready = $true
            break
        }
        catch { Start-Sleep -Seconds 10 }
    }
    $lines = @("gateway ready: $ready")
    if ($ready) {
        $body = '{"model":"Qwen/Qwen2.5-0.5B-Instruct","messages":[{"role":"user","content":"What is the capital of France?"}],"max_tokens":16,"stream":true}'
        $chat = Invoke-WebRequest -UseBasicParsing -Method Post -ContentType "application/json" -Body $body http://127.0.0.1:8080/v1/chat/completions
        $lines += "chat status: $($chat.StatusCode)"
        $lines += "stream finished: $($chat.Content -match '\[DONE\]')"
        Start-Sleep -Seconds 20
        $targets = (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9090/api/v1/targets).Content | ConvertFrom-Json
        $lines += $targets.data.activeTargets | ForEach-Object { "prometheus target $($_.labels.job): $($_.health)" }
    }
    $lines | Tee-Object -FilePath "$out\check.txt"
}
finally {
    docker compose down
}
