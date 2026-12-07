# Part A stage 1: exploratory analyses (post-unblinding; not confirmatory)

## A3. Block-, run- and event-level one-sided 95% upper bounds

A block (or scored run) is failing if it contains any M, U or L event. Exact binomial (Clopper-Pearson) one-sided bounds; the block- and run-level bounds do not assume independence of events within a block, only of blocks (runs); the event-level bound assumes independent events, as in Table 5.

| Group | Failing blocks | Block bound % | Failing runs | Run bound % | Error events | Event bound % |
|---|---|---|---|---|---|---|
| frx-native | 0/6 | 39.3 | 0/12 | 22.1 | 0/1440 | 0.208 |
| frx-hv | 0/6 | 39.3 | 0/12 | 22.1 | 0/1440 | 0.208 |
| WSL2 | 0/6 | 39.3 | 0/12 | 22.1 | 0/1440 | 0.208 |
| sham | 0/6 | 39.3 | 0/12 | 22.1 | 0/1440 | 0.208 |
| PID+1 | 0/6 | 39.3 | 0/12 | 22.1 | 0/1440 | 0.208 |
| E1 (all arms) | 0/18 | 15.3 | 0/36 | 8.0 | 0/4320 | 0.069 |
| E2 (both conditions) | 0/12 | 22.1 | 0/24 | 11.7 | 0/2880 | 0.104 |
| All confirmatory blocks | 0/30 | 9.5 | 0/60 | 4.9 | 0/7200 | 0.042 |

## A2.3. Export hold by `event_type`

| Condition | event_type | n with hold | n without hold | held > 5 s | min s | median s | max s |
|---|---|---|---|---|---|---|---|
| frx-native | api_exec | 720 | 0 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| frx-native | in_pod_child | 715 | 5 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| frx-hv | api_exec | 720 | 0 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| frx-hv | in_pod_child | 714 | 6 | 0 (0.0%) | 0.00 | 0.00 | 0.51 |
| WSL2 | api_exec | 720 | 0 | 600 (83.3%) | 0.00 | 28.78 | 30.00 |
| WSL2 | in_pod_child | 719 | 1 | 600 (83.4%) | 0.00 | 28.82 | 30.00 |
| sham | api_exec | 720 | 0 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| sham | in_pod_child | 715 | 5 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| PID+1 | api_exec | 720 | 0 | 720 (100.0%) | 28.00 | 28.99 | 30.00 |
| PID+1 | in_pod_child | 720 | 0 | 720 (100.0%) | 28.00 | 29.01 | 30.00 |

## A2.3. Export hold by `location`

| Condition | location | n with hold | n without hold | held > 5 s | min s | median s | max s |
|---|---|---|---|---|---|---|---|
| frx-native | D | 478 | 2 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| frx-native | T-a | 479 | 1 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| frx-native | T-b | 478 | 2 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| frx-hv | D | 478 | 2 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| frx-hv | T-a | 478 | 2 | 0 (0.0%) | 0.00 | 0.00 | 0.51 |
| frx-hv | T-b | 478 | 2 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| WSL2 | D | 479 | 1 | 400 (83.5%) | 0.00 | 28.85 | 30.00 |
| WSL2 | T-a | 480 | 0 | 400 (83.3%) | 0.00 | 28.79 | 30.00 |
| WSL2 | T-b | 480 | 0 | 400 (83.3%) | 0.00 | 28.73 | 29.99 |
| sham | D | 479 | 1 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| sham | T-a | 479 | 1 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| sham | T-b | 477 | 3 | 0 (0.0%) | 0.00 | 0.00 | 0.00 |
| PID+1 | D | 480 | 0 | 480 (100.0%) | 28.01 | 28.98 | 30.00 |
| PID+1 | T-a | 480 | 0 | 480 (100.0%) | 28.00 | 29.00 | 30.00 |
| PID+1 | T-b | 480 | 0 | 480 (100.0%) | 28.00 | 29.01 | 30.00 |

## A2.2. WSL2 blocks by round

| Round | Arm order | WSL2 position | Preceding arm | Parent field % | Max hold s | Held > 5 s |
|---|---|---|---|---|---|---|
| R1 | WSL2 → frx-native → frx-hv | 1 | (first in round) | 100.0 | 0.00 | 0/239 |
| R2 | frx-native → frx-hv → WSL2 | 3 | frx-hv | 0.0 | 30.00 | 240/240 |
| R3 | frx-native → WSL2 → frx-hv | 2 | frx-native | 0.0 | 30.00 | 240/240 |
| R4 | WSL2 → frx-hv → frx-native | 1 | (first in round) | 0.0 | 29.99 | 240/240 |
| R5 | frx-hv → frx-native → WSL2 | 3 | frx-native | 0.0 | 30.00 | 240/240 |
| R6 | frx-hv → WSL2 → frx-native | 2 | frx-hv | 0.0 | 30.00 | 240/240 |

### A2.2. Run fields that are not identical across the 12 WSL2 scored runs

All run fields except identifiers (experiment, unit, run, code, kind) and `counts`, flattened; values shown as JSON (truncated). Fields identical in every WSL2 run are omitted. This lists differences; it does not identify a cause.

| Field path | Pattern | R1 values | R2-R6 values |
|---|---|---|---|

