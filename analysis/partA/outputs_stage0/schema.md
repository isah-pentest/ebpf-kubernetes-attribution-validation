# Part A stage 0: schema inventory (structure only; no values interpreted)


## events.jsonl: 11100 records

| key path | type | records |
|---|---|---|
| class | str | 11100 |
| class_with_late | str | 11100 |
| code | str | 11100 |
| controller_records | int | 11100 |
| event_type | str | 11100 |
| experiment | str | 11100 |
| flags | list | 11100 |
| hold_s | float | 10705 |
| hold_s | null | 395 |
| kind | str | 11100 |
| location | str | 11100 |
| oracle | bool | 11100 |
| parent_present | bool | 10740 |
| parent_present | null | 360 |
| pid_check | dict | 600 |
| pid_check | null | 10500 |
| pid_check.process.pid | bool | 480 |
| pid_check.process.pod.container.pid | bool | 600 |
| process_pid_evaluable | bool | 11100 |
| run | str | 11100 |
| seq | int | 11100 |
| unit | str | 11100 |

- distinct `experiment`: E1 (6840), E2 (3120), E3 (1140)

- distinct `kind`: scored (7200), selftest (3240), warmup (660)

- distinct `event_type`: api_exec (5547), in_pod_child (5553)

- distinct `location`: D (3704), T-a (3697), T-b (3699)

- distinct `class`: C (10380), L (360), U (360)

- distinct `oracle`: False (10500), True (600)

## runs.jsonl: 120 records

| key path | type | records |
|---|---|---|
| N_verified | int | 120 |
| chain | dict | 108 |
| chain | null | 12 |
| chain.containerd_depth | list | 108 |
| chain.containerd_depth[] | int | 216 |
| chain.pass | bool | 84 |
| chain.pass | null | 24 |
| code | str | 120 |
| completed | bool | 120 |
| counts | dict | 120 |
| counts.C | int | 120 |
| counts.L | int | 120 |
| counts.M | int | 120 |
| counts.U | int | 120 |
| counts.X | int | 120 |
| experiment | str | 120 |
| kind | str | 120 |
| metrics | dict | 120 |
| metrics.F_prime_S6 | float | 120 |
| metrics.L_rate | float | 120 |
| metrics.M_rate | float | 120 |
| metrics.U_rate | float | 120 |
| metrics.conditional_accuracy | float | 117 |
| metrics.conditional_accuracy | null | 3 |
| metrics.contradiction_rate | float | 120 |
| metrics.fidelity_F | float | 120 |
| metrics.pid_consistency | float | 60 |
| metrics.pid_consistency | null | 60 |
| metrics.recovery | float | 120 |
| metrics.verification_rate | float | 120 |
| run | str | 120 |
| selftest_verdict | null | 93 |
| selftest_verdict | str | 27 |
| sensor_drops | float | 117 |
| sensor_drops | int | 3 |
| unit | str | 120 |

- distinct `experiment`: E1 (72), E2 (36), E3 (12)

- distinct `kind`: scored (60), selftest (27), warmup (33)

- distinct `run`: S1 (30), S2 (30), ST (18), ST0 (3), STM (3), STO (3), W (33)

- distinct `unit`: R1 (12), R2 (12), R3 (12), R4 (12), R5 (12), R6 (24), S1 (6), S2 (6), S3 (6), S4 (6), S5 (6), S6 (6)

## runs.jsonl `chain` structure (all runs)

| key path | type | runs |
|---|---|---|
| chain.containerd_depth | list | 108 |
| chain.containerd_depth[] | int | 216 |
| chain.pass | bool | 84 |
| chain.pass | null | 24 |

## results.json top-level keys

- `block_F`: dict, 30 entries
- `diagnostics`: dict, 30 entries
- `m_events`: list, 0 entries
- `primary`: dict, 2 entries
- `secondary`: dict, 5 entries
- `selftest`: list, 27 entries
- `sensitivity`: dict, 5 entries
- `diagnostics` per-block fields: hold_max_s (float), parent_share (float)

## schedule.json structure

| key path | type | count |
|---|---|---|
| e1_e3_sessions | list | 1 |
| e1_e3_sessions[] | dict | 18 |
| e1_e3_sessions[].arm | str | 18 |
| e1_e3_sessions[].blocks | list | 18 |
| e1_e3_sessions[].blocks[] | dict | 21 |
| e1_e3_sessions[].session | str | 18 |
| e1_rounds | list | 1 |
| e1_rounds[] | dict | 6 |
| e1_rounds[].order | list | 6 |
| e1_rounds[].order[] | str | 18 |
| e1_rounds[].round | int | 6 |
| e2_sessions | list | 1 |
| e2_sessions[] | dict | 6 |
| e2_sessions[].arm | str | 6 |
| e2_sessions[].blocks | list | 6 |
| e2_sessions[].blocks[] | dict | 12 |
| e2_sessions[].order | list | 6 |
| e2_sessions[].order[] | str | 12 |
| e2_sessions[].session | str | 6 |
| generator | str | 1 |
| master_seed_sha256 | str | 1 |
