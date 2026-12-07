# Validating eBPF Process Attribution for Kubernetes Forensics: A Ground-Truth Evaluation Across Hosting Environments

Code, frozen protocol files, attempt ledger, coded dataset and analysis outputs of the study. The filtered
raw evidence (153 release packages) is archived separately on Zenodo (see *Data*).

**Authors:** Isah Mohammed ([ORCID 0009-0008-0618-744X](https://orcid.org/0009-0008-0618-744X)) and
Narasimha K. Shashidhar ([ORCID 0000-0002-4877-158X](https://orcid.org/0000-0002-4877-158X)),
Department of Computer Science, Sam Houston State University.
**Repository:** https://github.com/isah-pentest/ebpf-kubernetes-attribution-validation

## What the study did
Tetragon 1.8.0 recorded witnessed process executions in a kind v1.37.0 cluster. Every event carried a
nonce and a ground-truth identity (namespace, pod, container), so each sensor record could be scored
as correctly attributed (C), misattributed (M), unattributed (U) or lost (L).

| Experiment | Question | Design |
|---|---|---|
| E1 | Does the hosting environment change attribution? | frx-native (bare metal), frx-hv (Hyper-V VM), WSL2; 6 rounds × 3 arms, arm order seeded per round |
| E2 | Does one added PID-namespace level for the container runtime change attribution? | frx-hv, sham vs PID+1, 6 sessions, order randomized per session |
| E3 | Does the self-test detect faults? | no-fault self-test in 18 E1 blocks; live faults per arm; record-level fault injection |

The analysis plan was fixed and time-stamped before data collection (`docs/`). Condition labels were
coded, and the frozen confirmatory analysis was run once and hashed before the label key was opened.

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
| `analysis/outputs/`, `analysis/make_outputs.py` | tables (CSV, Markdown, LaTeX), figures (PDF, PNG), `captions.md`, and the script that produced them |
| `analysis/partA/` | exploratory analyses added after unblinding, with scripts and outputs (see its README) |
| `tools/` | close-out check of the evidence stores; dataset comparison used by `reproduce.sh` |
| `framework/` | added in v1.1.0: scorer specification, JSON Schemas, conformance vectors, verification tools and a scorer with an adapter interface (see `framework/README.md`); `harness/` and `freeze/` are unchanged |
| `docs/` | preregistered analysis plan (PDF) |

Outputs in `analysis/outputs/`:
- **Tables:** T1 design; T2 event accounting; T3 confirmatory results (θ1 WSL2 − frx-hv, θ2 PID+1 − sham); T4a–c secondary pairs and metrics; T5 misattributions; T6 PID fields; T7a–c self-test.
- **Supplementary tables:** S1a, S1b sensitivity analyses; S3 per-block diagnostics; S4 package hashes.
- **Figures:** F2, F3 fidelity and paired differences; F5 record-level detection vs 1 − (1 − q)^K; F6, F7 export hold and parent-field presence.

## Reproduce
```bash
./reproduce.sh                                    # steps 1-5 from this repository
./reproduce.sh attrib-evidence-release-v1.tar     # plus step 6 with the Zenodo evidence archive
```
The six steps check file hashes, the frozen schedule and harness, and the ledger chain. They then re-run the confirmatory analysis, regenerate the tables, and re-export the coded dataset from the release copies, comparing each result with the published one. `tools/compare_datasets.py` documents the two expected differences that the release filter introduces. Requires Python 3.10+, with numpy and matplotlib for step 5 (versions in `analysis/python-env.txt`).

## Data
Evidence dataset (153 release packages, datasheet and checksums; CC BY 4.0), archived on Zenodo:
https://doi.org/10.5281/zenodo.24910062 (resolves to the latest version). Verify the archive after download:
`attrib-evidence-release-v1.tar`, SHA-256 `3630ce03b1c09e3a64a39643f3564f809d0df666c31d85e9c2e5a8d3996dd605`.

The sealed evidence packages stay with the authors. The public copies were produced by
`harness/analysis/release_filter.py`: witness records only, reduced to identity, PID, namespace, time,
exec-ID and flag fields; per-event scoring verified identical; privacy scan 0 identifying items.
See `DATASHEET.md`.

## How to cite
Please cite the article and the archived version of this repository. Each GitHub release is archived
on Zenodo with its own DOI. Citation metadata are in `CITATION.cff`; GitHub shows them under "Cite this
repository". The article reference will be added on publication.

## Licence
Code: MIT (`LICENSE`). Data, documentation, figures and tables: CC BY 4.0 (`LICENSE-DATA.md`).
