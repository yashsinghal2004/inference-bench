# Batched decode on this GPU

Source: `results/20261224T104147Z-gpu-diagnose/cells/`.

| variant | concurrency | requests | output tok/s | TPOT p50 ms |
|---|--:|--:|--:|--:|
| vLLM stock | 1 | 8 | 68 | 10 |
| vLLM stock | 2 | 8 | 10 | 194 |
| vLLM stock | 4 | 16 | 19 | 191 |
| vLLM eager | 1 | 8 | 18 | 48 |
| vLLM eager | 2 | 8 | 10 | 197 |
| vLLM eager | 4 | 16 | 18 | 196 |
| vLLM sync scheduling | 1 | 8 | 57 | 12 |
| vLLM sync scheduling | 2 | 8 | 10 | 198 |
| vLLM sync scheduling | 4 | 16 | 18 | 196 |
