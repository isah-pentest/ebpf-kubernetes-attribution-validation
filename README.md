# Validating eBPF Process Attribution for Kubernetes Forensics: A Ground-Truth Evaluation Across Hosting Environments

Code, frozen protocol files, attempt ledger, coded dataset and analysis outputs of the study.
Repository: https://github.com/isah-pentest/ebpf-kubernetes-attribution-validation
The filtered raw evidence (153 release packages) is archived separately on Zenodo (see *Data*).

## What the study did
Tetragon 1.8.0 recorded witnessed process executions in a kind v1.37.0 cluster. Every event carried a
nonce and a ground-truth identity (namespace, pod, container), so each sensor record could be scored
as correctly attributed (C), misattributed (M), unattributed (U) or lost (L).

| Experiment | Question | Design |
|---|---|---|
| E1 | Does the hosting environment change attribution? | frx-native (bare metal), frx-hv (Hyper-V VM), WSL2; 6 rounds × 3 arms, arm order seeded per round |
| E2 | Does one added PID-namespace level for the container runtime change attribution? | frx-hv, sham vs PID+1, 6 sessions, order randomized per session |
| E3 | Does the self-test detect faults? | no-fault self-test in 18 E1 blocks; live faults per arm; record-level fault injection |

The analysis plan was fixed and time-stamped before data collection (`docs/`); condition labels were
coded and the frozen confirmatory analysis was run once and hashed before the label key was opened.

## Repository map
| Path | Content |
|---|---|
| `harness/` | frozen harness: workload generator, witness, field contract, scorer, self-test, ledger, export and analysis scripts (hashes in `freeze/harness.sha256`) |
| `freeze/` | seeded schedule, 120 plans, master seed, arm baselines, build and harness hash lists, `FREEZE.sha256` |
| `ledger/attempt_ledger.jsonl` | hash-chained attempt ledger (120 planned attempts, 273 state changes) |
| `analysis/dataset/` | coded dataset from the frozen export (`events.jsonl` 11,100 events, `runs.jsonl` 120 runs) |
| `analysis/results.json` | frozen confirmatory output (run once, hashed before unblinding) |
| `analysis/label_key.opened.json` | label key, opened after the confirmatory output was committed |
| `analysis/e3_record/` | record-level fault injection results (seeded) |
| `analysis/outputs/` | tables (CSV, Markdown, LaTeX), figures (PDF, PNG) and `captions.md` |
| `analysis/make_outputs.py` | script that produced `analysis/outputs/` |
| `tools/` | close-out check of the evidence stores; dataset comparison used by `reproduce.sh` |
| `docs/` | preregistered analysis plan (PDF) |

### Figures and tables
| Output | Content |
|---|---|
| T1 | design and constants |
| T2 | event accounting per condition with exact intervals |
| T3 | confirmatory results (θ1 WSL2 − frx-hv, θ2 PID+1 − sham) |
| T4a–c | secondary E1 pairs, per-condition metrics, wrapper comparison |
| T5 | misattribution events |
| T6 | PID-field consistency on the PID-oracle subset |
| T7a–c | self-test: no-fault verdicts, live faults, record-level detection |
| S1a, S1b, S3, S4 | sensitivity analyses, per-block diagnostics, package hashes |
| F2, F3 | E1 and E2 attribution fidelity and paired differences |
| F5 | record-level fault detection vs 1 − (1 − q)^K |
| F6 | export hold, E1 (diagnostic) |
| F7 | parent-field presence per block and E2 export hold (exploratory) |

## Reproduce
```bash
./reproduce.sh                                    # steps 1-5 from this repository
./reproduce.sh attrib-evidence-release-v1.tar     # plus step 6 with the Zenodo evidence archive
```
Steps: file hashes; frozen schedule and harness; ledger chain; confirmatory analysis re-run and
compared by hash; tables and captions regenerated and compared; coded dataset re-exported from the
public release copies and compared field by field (`tools/compare_datasets.py` documents the two
expected differences that the release filter introduces). Python 3.10+; numpy and matplotlib for
step 5 (versions in `analysis/python-env.txt`).

## Data
Evidence dataset (153 release packages, datasheet): https://doi.org/10.5281/zenodo.24910063
(DOI reserved; the record is published at article submission).

The sealed evidence packages stay with the authors. The public copies were produced by
`harness/analysis/release_filter.py`: witness records only, reduced to identity, PID, namespace, time,
exec-ID and flag fields; per-event scoring verified identical; privacy scan 0 identifying items.
See `DATASHEET.md`.

## Licence and citation
Code: MIT (`LICENSE`). Data, documentation, figures and tables: CC BY 4.0 (`LICENSE-DATA.md`).
Please cite the article and the archived version of this repository (`CITATION.cff`).

## Exploratory analyses (Part A)

Scripts and outputs of the exploratory analyses added after unblinding are in `analysis/partA/` (see its README).
