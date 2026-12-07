# Part A stage 2: parent fields and event-cache counters (release copies; exploratory)

Counter increases are metrics_after minus metrics_before of each scored run, summed over the two runs of a block. They count all processes seen by the agent in that interval, not only witness executions.

| Condition | Blocks | Witness records | Parent present | Absent, parent_exec_id present | Δ parent_retries (block min–max) | Δ parent_fail_exec (block min–max) | Δ ancestors_retries (block min–max) | Δ pod_retries (block min–max) | Δ pod_fail_exec (block min–max) | Δ process_retries (block min–max) | Δ cache_inserts (block min–max) | Δ finalize_failed (block min–max) | Δ watcher_pod_errors (block min–max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| frx-native | 6 | 1440 | 1440 | 0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 |
| frx-hv | 6 | 1440 | 1440 | 0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 |
| WSL2 | 6 | 1440 | 240 | 1200 | 21301–28847 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 1414–1920 | 0–0 | 0–0 |
| sham | 6 | 1440 | 1440 | 0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 |
| PID+1 | 6 | 1440 | 0 | 1440 | 10818–10874 | 0–0 | 0–0 | 0–0 | 0–0 | 0–0 | 710–720 | 0–0 | 0–0 |

## Per block

| Condition | Unit | Witness records | Parent field present | Parent field absent | Absent but parent_exec_id present | Δ parent_retries | Δ parent_fail_exec | Δ ancestors_retries | Δ pod_retries | Δ pod_fail_exec | Δ process_retries | Δ cache_inserts | Δ finalize_failed | Δ watcher_pod_errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| frx-native | R1 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-native | R2 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-native | R3 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-native | R4 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-native | R5 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-native | R6 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-hv | R1 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-hv | R2 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-hv | R3 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-hv | R4 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-hv | R5 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| frx-hv | R6 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| WSL2 | R1 | 240 | 240 | 0 | 0 | 21301 | 0 | 0 | 0 | 0 | 0 | 1414 | 0 | 0 |
| WSL2 | R2 | 240 | 0 | 240 | 240 | 28788 | 0 | 0 | 0 | 0 | 0 | 1916 | 0 | 0 |
| WSL2 | R3 | 240 | 0 | 240 | 240 | 28691 | 0 | 0 | 0 | 0 | 0 | 1914 | 0 | 0 |
| WSL2 | R4 | 240 | 0 | 240 | 240 | 28706 | 0 | 0 | 0 | 0 | 0 | 1912 | 0 | 0 |
| WSL2 | R5 | 240 | 0 | 240 | 240 | 28847 | 0 | 0 | 0 | 0 | 0 | 1920 | 0 | 0 |
| WSL2 | R6 | 240 | 0 | 240 | 240 | 25723 | 0 | 0 | 0 | 0 | 0 | 1706 | 0 | 0 |
| sham | S1 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sham | S2 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sham | S3 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sham | S4 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sham | S5 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sham | S6 | 240 | 240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| PID+1 | S1 | 240 | 0 | 240 | 240 | 10818 | 0 | 0 | 0 | 0 | 0 | 710 | 0 | 0 |
| PID+1 | S2 | 240 | 0 | 240 | 240 | 10870 | 0 | 0 | 0 | 0 | 0 | 714 | 0 | 0 |
| PID+1 | S3 | 240 | 0 | 240 | 240 | 10874 | 0 | 0 | 0 | 0 | 0 | 720 | 0 | 0 |
| PID+1 | S4 | 240 | 0 | 240 | 240 | 10837 | 0 | 0 | 0 | 0 | 0 | 716 | 0 | 0 |
| PID+1 | S5 | 240 | 0 | 240 | 240 | 10824 | 0 | 0 | 0 | 0 | 0 | 716 | 0 | 0 |
| PID+1 | S6 | 240 | 0 | 240 | 240 | 10829 | 0 | 0 | 0 | 0 | 0 | 718 | 0 | 0 |
