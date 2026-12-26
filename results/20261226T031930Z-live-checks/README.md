# Live checks, 2026-12-26, after the gateway error-handling fix

Run on **battery power**: pass/fail results apply; the TTFT and TPOT figures in this folder are not
performance evidence. A console decode error in the `vllm bench serve` step (cp1252) was fixed
afterwards in `bench/servers.py`; the summary lines were captured.
