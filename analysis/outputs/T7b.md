**T7b. Live faults per arm (E3, demonstration; no rate)**

| Arm | Fault | Verdict | Event classes (K = 120) |
|---|---|---|---|
| frx-native | none (no-fault) | PASS | C 120 |
| frx-native | F-meta (metadata enrichment off) | FAIL | U 120 |
| frx-native | F-off (sensor stopped) | UNSUPPORTED | L 120 |
| frx-hv | none (no-fault) | PASS | C 120 |
| frx-hv | F-meta (metadata enrichment off) | FAIL | U 120 |
| frx-hv | F-off (sensor stopped) | UNSUPPORTED | L 120 |
| WSL2 | none (no-fault) | PASS | C 120 |
| WSL2 | F-meta (metadata enrichment off) | FAIL | U 120 |
| WSL2 | F-off (sensor stopped) | UNSUPPORTED | L 120 |

Expected: no-fault PASS; F-meta FAIL or UNSUPPORTED; F-off UNSUPPORTED or FAIL; never PASS under a fault.
