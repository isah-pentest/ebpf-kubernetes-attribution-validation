**T7a. Self-test without fault: verdict vs scored-run classes (18 E1 blocks)**

| Fault | Arm | Blocks | Verdicts / rates [exact 95% CI, %] | Blocks with U/M/L in scored runs |
|---|---|---|---|---|
| E1 no-fault | frx-native | 6 | PASS 6 | 0 |
| E1 no-fault | frx-hv | 6 | PASS 6 | 0 |
| E1 no-fault | WSL2 | 6 | PASS 6 | 0 |
| E1 no-fault | all arms | 18 | false assurance 0/0 (no block with scored errors: not estimable); false alarm 0/18 [0.00, 18.53] | 0 |

False assurance = PASS with U, M or L in the block's scored runs; false alarm = FAIL with none. A PASS is reported with K = 120 and its one-sided 95% bound of 2.47%.
