# Part A stage 3: holds and cache counters against the deployed cache settings (exploratory)

Deployed settings (rendered manifest): event-cache-retries N = 15, event-cache-retry-delay D = 2 s. Export window for an event that never obtains its parent: [(N − 1)·D, N·D] = [28, 30] s.

## M1. Scored events held longer than 5 s

| Condition | Held > 5 s | Min hold s | Max hold s | In window (exact) | In window ± 0.05 s |
|---|---|---|---|---|---|
| frx-native | 0 | n/a | n/a | n/a | n/a |
| frx-hv | 0 | n/a | n/a | n/a | n/a |
| WSL2 | 1200 | 28.00 | 30.00 | 1200/1200 | 1200/1200 |
| sham | 0 | n/a | n/a | n/a | n/a |
| PID+1 | 1440 | 28.00 | 30.00 | 1438/1440 | 1440/1440 |

## M2. Parent-info retries per cache insertion (stage 2 counters, per block)

| Condition | Unit | Δ parent_retries | Δ cache_inserts | Retries per insertion |
|---|---|---|---|---|
| WSL2 | R1 | 21301 | 1414 | 15.06 |
| WSL2 | R2 | 28788 | 1916 | 15.03 |
| WSL2 | R3 | 28691 | 1914 | 14.99 |
| WSL2 | R4 | 28706 | 1912 | 15.01 |
| WSL2 | R5 | 28847 | 1920 | 15.02 |
| WSL2 | R6 | 25723 | 1706 | 15.08 |
| PID+1 | S1 | 10818 | 710 | 15.24 |
| PID+1 | S2 | 10870 | 714 | 15.22 |
| PID+1 | S3 | 10874 | 720 | 15.10 |
| PID+1 | S4 | 10837 | 716 | 15.14 |
| PID+1 | S5 | 10824 | 716 | 15.12 |
| PID+1 | S6 | 10829 | 718 | 15.08 |

| Runtime PID depth | Blocks | Blocks with parent-info retries > 0 |
|---|---|---|
| 0 | 18 | 0 |
| 1 | 12 | 12 |

| Condition | Blocks with insertions | Retries per insertion (min–max) | Pooled |
|---|---|---|---|
| WSL2 | 6 | 14.99–15.08 | 15.03 |
| PID+1 | 6 | 15.08–15.24 | 15.15 |

All blocks with insertions: 12; retries per insertion 14.99–15.24 (N = 15).
