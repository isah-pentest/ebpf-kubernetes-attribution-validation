**S1a. Sensitivity analyses S1, S3, S6, S7**

| Analysis | Contrast | Units | Estimate (pts) | p | Interval (pts) | Wording |
|---|---|---|---|---|---|---|
| S1_exclude_runs_with_sensor_drops | θ1 WSL2 − frx-hv | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S1_exclude_runs_with_sensor_drops | WSL2 − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S1_exclude_runs_with_sensor_drops | frx-hv − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S1_exclude_runs_with_sensor_drops | θ2 PID+1 − sham | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S3_exclude_failed_manipulation_checks | θ1 WSL2 − frx-hv | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S3_exclude_failed_manipulation_checks | WSL2 − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S3_exclude_failed_manipulation_checks | frx-hv − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S3_exclude_failed_manipulation_checks | θ2 PID+1 − sham | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S6_F_prime_C_over_N_plus_X | θ1 WSL2 − frx-hv | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S6_F_prime_C_over_N_plus_X | WSL2 − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S6_F_prime_C_over_N_plus_X | frx-hv − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S6_F_prime_C_over_N_plus_X | θ2 PID+1 − sham | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S7_late_records_counted | θ1 WSL2 − frx-hv | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S7_late_records_counted | WSL2 − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S7_late_records_counted | frx-hv − frx-native | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |
| S7_late_records_counted | θ2 PID+1 − sham | 6 | +0.00 | 1.0000 | [+0.00, +0.00] | practically negligible under these conditions |

S3 excludes blocks whose chain check failed; E1 WSL2 chain records are recorded without an expectation (frozen session_steps.py), so no WSL2 block can be excluded by S3.
