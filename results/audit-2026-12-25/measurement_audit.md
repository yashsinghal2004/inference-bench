# Measurement audit: recomputed from raw records

Separate code from the report renderer. `v1` is the metric the run was published with,
`v2` rejects missing or impossible timing, `from schedule` also times TTFT and end-to-end
from the planned arrival rather than the actual submission.

| run | cell, target | offered | compliant v1 | v2 | from schedule | timeouts | compliant req/s | matches report |
|---|---|--:|--:|--:|--:|--:|--:|---|
| 20261224T101520Z-cpu-r0 | closed-c1-long, R0 | 24 | 24 | 24 | 24 | 0 | 0.145 | True |
| 20261224T101520Z-cpu-r0 | closed-c1-short, R0 | 24 | 24 | 24 | 24 | 0 | 0.181 | True |
| 20261224T101520Z-cpu-r0 | closed-c2-short, R0 | 24 | 3 | 3 | 3 | 0 | 0.024 | True |
| 20261224T102349Z-gpu-pilot | closed-c1-short, R0 | 8 | 8 | 8 | 8 | 0 | 0.256 | True |
| 20261224T102349Z-gpu-pilot | closed-c1-short, R1 | 8 | 8 | 8 | 8 | 0 | 1.208 | True |
| 20261224T102349Z-gpu-pilot | closed-c1-short, R2 | 8 | 8 | 8 | 8 | 0 | 1.210 | True |
| 20261224T102349Z-gpu-pilot | closed-c16-mixed, R1 | 48 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c16-mixed, R2 | 48 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c32-mixed, R1 | 64 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c32-mixed, R2 | 64 | 0 | 0 | 0 | 64 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c4-long, R0 | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c4-long, R1 | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c4-long, R2 | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c4-short, R0 | 16 | 1 | 1 | 1 | 0 | 0.013 | True |
| 20261224T102349Z-gpu-pilot | closed-c4-short, R1 | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T102349Z-gpu-pilot | closed-c4-short, R2 | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T104147Z-gpu-diagnose | closed-c1-short, default | 8 | 8 | 8 | 8 | 0 | 1.064 | True |
| 20261224T104147Z-gpu-diagnose | closed-c1-short, eager | 8 | 8 | 8 | 8 | 0 | 0.288 | True |
| 20261224T104147Z-gpu-diagnose | closed-c1-short, syncsched | 8 | 8 | 8 | 8 | 0 | 0.889 | True |
| 20261224T104147Z-gpu-diagnose | closed-c2-short, default | 8 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T104147Z-gpu-diagnose | closed-c2-short, eager | 8 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T104147Z-gpu-diagnose | closed-c2-short, syncsched | 8 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T104147Z-gpu-diagnose | closed-c4-short, default | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T104147Z-gpu-diagnose | closed-c4-short, eager | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261224T104147Z-gpu-diagnose | closed-c4-short, syncsched | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T061217Z-gpu-native | closed-c1-short, native | 8 | 8 | 8 | 8 | 0 | 1.231 | True |
| 20261225T061217Z-gpu-native | closed-c2-short, native | 8 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T061217Z-gpu-native | closed-c4-short, native | 16 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T061623Z-gpu-core | closed-c1-short, R0 | 72 | 72 | 72 | 72 | 0 | 0.423 | True |
| 20261225T061623Z-gpu-core | closed-c1-short, R1 | 72 | 72 | 72 | 72 | 0 | 1.169 | True |
| 20261225T061623Z-gpu-core | closed-c1-short, R2 | 72 | 72 | 72 | 72 | 0 | 1.077 | True |
| 20261225T061623Z-gpu-core | closed-c1-short, R3 | 72 | 72 | 72 | 72 | 0 | 1.170 | True |
| 20261225T061623Z-gpu-core | closed-c8-mixed, R2 | 96 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T061623Z-gpu-core | closed-c8-mixed, R3 | 96 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T061623Z-gpu-core | closed-c8-mixed, R3T | 96 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T061623Z-gpu-core | open-0.25, R1 | 60 | 18 | 18 | 18 | 0 | 0.065 | True |
| 20261225T061623Z-gpu-core | open-0.25, R2 | 60 | 17 | 17 | 17 | 0 | 0.062 | True |
| 20261225T061623Z-gpu-core | open-0.25, R3 | 60 | 49 | 49 | 49 | 0 | 0.202 | True |
| 20261225T061623Z-gpu-core | open-0.5, R1 | 126 | 11 | 11 | 11 | 0 | 0.038 | True |
| 20261225T061623Z-gpu-core | open-0.5, R2 | 126 | 11 | 11 | 11 | 0 | 0.038 | True |
| 20261225T061623Z-gpu-core | open-0.5, R3 | 126 | 89 | 89 | 88 | 0 | 0.341 | True |
| 20261225T061623Z-gpu-core | open-1.0, R1 | 234 | 4 | 4 | 4 | 0 | 0.013 | True |
| 20261225T061623Z-gpu-core | open-1.0, R2 | 234 | 4 | 4 | 4 | 0 | 0.013 | True |
| 20261225T061623Z-gpu-core | open-1.0, R3 | 234 | 129 | 129 | 129 | 0 | 0.485 | True |
| 20261225T061623Z-gpu-core | open-2.0, R1 | 324 | 2 | 2 | 2 | 0 | 0.009 | True |
| 20261225T061623Z-gpu-core | open-2.0, R2 | 324 | 2 | 2 | 2 | 178 | 0.009 | True |
| 20261225T061623Z-gpu-core | open-2.0, R3 | 324 | 7 | 7 | 7 | 39 | 0.027 | True |
| 20261225T073509Z-gpu-prefix | repeated-c1, cache-off | 72 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T073509Z-gpu-prefix | repeated-c1, cache-on | 72 | 69 | 69 | 69 | 0 | 1.246 | True |
| 20261225T073509Z-gpu-prefix | unique-c1, cache-off | 72 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T073509Z-gpu-prefix | unique-c1, cache-on | 72 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T075424Z-gpu-quant | closed-c1-long, fp16 | 72 | 0 | 0 | 0 | 0 | 0.000 | True |
| 20261225T075424Z-gpu-quant | closed-c1-short, fp16 | 72 | 72 | 72 | 72 | 0 | 1.174 | True |
| 20261225T080639Z-cpu-admission | open-0.08, Q1 | 27 | 24 | 24 | 24 | 0 | 0.086 | True |
| 20261225T080639Z-cpu-admission | open-0.08, Q64 | 27 | 24 | 24 | 24 | 0 | 0.086 | True |
| 20261225T080639Z-cpu-admission | open-0.15, Q1 | 50 | 39 | 39 | 39 | 0 | 0.122 | True |
| 20261225T080639Z-cpu-admission | open-0.15, Q64 | 50 | 36 | 36 | 36 | 0 | 0.110 | True |
| 20261225T080639Z-cpu-admission | open-0.30, Q1 | 107 | 49 | 49 | 48 | 0 | 0.137 | True |
| 20261225T080639Z-cpu-admission | open-0.30, Q64 | 107 | 7 | 7 | 7 | 49 | 0.017 | True |
| 20261225T105540Z-cpu-int8 | closed-c1-long, FP32 | 24 | 24 | 24 | 24 | 0 | 0.133 | True |
| 20261225T105540Z-cpu-int8 | closed-c1-long, INT8 | 24 | 24 | 24 | 24 | 0 | 0.187 | True |
| 20261225T105540Z-cpu-int8 | closed-c1-short, FP32 | 24 | 24 | 24 | 24 | 0 | 0.170 | True |
| 20261225T105540Z-cpu-int8 | closed-c1-short, INT8 | 24 | 24 | 24 | 24 | 0 | 0.209 | True |
| 20261225T110840Z-cpu-confirm | open-0.30, Q1 | 103 | 35 | 35 | 35 | 0 | 0.097 | True |
| 20261225T110840Z-cpu-confirm | open-0.30, Q64 | 33 | 2 | 2 | 2 | 16 | 0.015 | True |
| 20261225T111839Z-gpu-confirm | open-0.5, R1 | 38 | 5 | 5 | 5 | 0 | 0.053 | True |
| 20261225T111839Z-gpu-confirm | open-0.5, R3 | 38 | 26 | 26 | 26 | 0 | 0.308 | True |
| 20261225T111839Z-gpu-confirm | open-1.0, R1 | 70 | 1 | 1 | 1 | 0 | 0.010 | True |
| 20261225T111839Z-gpu-confirm | open-1.0, R3 | 70 | 34 | 34 | 34 | 0 | 0.397 | True |
| 20261225T135242Z-gpu-confirm | open-0.5, R1 | 124 | 9 | 9 | 9 | 0 | 0.031 | True |
| 20261225T135242Z-gpu-confirm | open-0.5, R3 | 124 | 95 | 95 | 95 | 0 | 0.364 | True |
| 20261225T135242Z-gpu-confirm | open-1.0, R1 | 234 | 2 | 2 | 2 | 0 | 0.007 | True |
| 20261225T135242Z-gpu-confirm | open-1.0, R3 | 234 | 109 | 109 | 109 | 0 | 0.409 | True |
| 20261225T141859Z-cpu-confirm | open-0.30, Q1 | 103 | 41 | 41 | 41 | 0 | 0.112 | True |
| 20261225T141859Z-cpu-confirm | open-0.30, Q64 | 103 | 4 | 4 | 4 | 54 | 0.010 | True |
