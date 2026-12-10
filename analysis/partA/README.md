# Part A: exploratory analyses after unblinding

These analyses were added after the key was opened and the reporting outputs were committed. They are exploratory and change no confirmatory result (manuscript Sections 3.7 and 4.5).

| Stage | Script | Inputs | Output |
|---|---|---|---|
| 0 | partA_stage0_probe.py | coded dataset, results, key, schedule; release packages | outputs_stage0 (structure only) |
| 1 | partA_stage1_analysis.py | coded dataset, results, key, schedule | outputs_stage1 (block-level bounds, holds by event type and location, WSL2 run fields) |
| 2 | partA_stage2_packages.py | as stage 1, plus the release packages (Zenodo archive) | outputs_stage2 (parent identifier, event-cache counters) |
| 3 | partA_stage3_mechanism.py | events, key, stage 2 block table, rendered sensor manifest (SHA-256 23cc72d1…a21e) | outputs_stage3 (holds and counters against 15 retries at 2 s) |
| 4 | check_parent_ids.py, check_parent_chain.py, check_procfs_pids.py, inspect_discriminators.py | filtered copies (identifiers); sealed originals (identifiers, ancestry, PIDs, counters) | outputs_stage4 (parent identifier, ancestry-record, PID-range and counter tables) |
| 5 | probe_kit/ (process_table_probe.py, decode_execve_map.py, table_vs_proc.py, extra_entries.py, alive_keys.py, wsl_pid_offset.py, parent_pod_chain.py, check_probe_numbers.py) | post hoc live probes (frx-hv, WSL2); filtered copies; sealed originals (parents) | outputs_stage5 (process-table dumps decoded, PID-offset and parent-pod tables, recomputation of the manuscript numbers) |

- Every script checks its inputs against the study-record hashes and stops on any mismatch. Stages 1–3 also stop if they do not reproduce the numbers already reported in the manuscript.
- `make_outputs_v3.py` is identical to `analysis/make_outputs.py`. It is included because the scripts import it under this name.
- `source_evidence/` holds the Tetragon v1.8.0 commit (a5a66783…02e1) and grep results for the event-cache settings and retry paths. The source files themselves are at https://github.com/cilium/tetragon/tree/v1.8.0.
- `REDACTIONS.md` lists the files whose absolute local paths were replaced.

Example (stage 1, from the repository root):

    python3 analysis/partA/partA_stage1_analysis.py --dataset analysis/dataset --results analysis/results.json \
      --key analysis/label_key.opened.json --schedule freeze/schedule.json --out /tmp/partA-stage1

## Clock-domain check

A later exploratory check of the export hold (record time against controller issue and completion times) is in `clock_domain/`; see its README.
