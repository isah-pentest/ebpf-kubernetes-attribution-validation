# Framework layer (added in v1.1.0)

This directory adds, beside the frozen v1.0.0 harness, a specification and verification tools for the attribution-validation method. Nothing under `harness/` or `freeze/` changes in v1.1.0, so `reproduce.sh` verifies the published study exactly as in v1.0.0.

| Path | Content |
|---|---|
| `FRAMEWORK.md` | scorer specification: inputs, observation rule, classes, flags, metrics, what is framework-level and what is bound to Tetragon 1.8.0, adapter interface, porting checklist, known limits |
| `scorer/attrib_scorer.py` | the v1.0.0 scorer with record-format access isolated in an adapter (`JsonEnvelopeAdapter`); option `--adapter` |
| `scorer/adapter_template.py` | skeleton for another record format; untested, not registered |
| `schemas/` | JSON Schemas (draft-07) for the truth line, the contract, the per-event output and the summary |
| `conformance/` | 26 test vectors (truth, records, late records, expected results) and `check_conformance.py` |
| `tools/regression_compare.py` | runs two scorers on the same inputs; per-event output must be byte-identical, summary identical apart from `scorer_sha256` |
| `tools/test_frozen_on_candidate.py` | runs the unchanged v1.0.0 scorer test file against `scorer/attrib_scorer.py` |
| `tools/make_vectors.py` | regenerates the vectors from the cases in the v1.0.0 test file |
| `sample_size.py`, `sample_size_table.md` | error-free sample sizes and bounds; detection probability of record-level faults |

## Verify (from the repository root, Python 3.10+, standard library only)

```bash
python3 -I framework/conformance/check_conformance.py --scorer framework/scorer/attrib_scorer.py --contract harness/contract/field_contract.v1.0.json
python3 -I framework/tools/test_frozen_on_candidate.py .
python3 -I framework/tools/regression_compare.py --old harness/scorer/attrib_scorer.py --new framework/scorer/attrib_scorer.py \
  --contract harness/contract/field_contract.v1.0.json --truth framework/conformance/truth.jsonl \
  --records framework/conformance/records.jsonl --late framework/conformance/late.jsonl
python3 -I framework/sample_size.py
```

## What was checked

For contract v1.0 (Tetragon 1.8.0) the refactored scorer gives the same per-event output and summary as the v1.0.0 scorer on the 26 conformance cases, passes the unchanged v1.0.0 test file (26 cases, four altered variants, collision check, end-to-end run, real smoke records), and, when substituted for the frozen scorer in `harness/analysis/export_dataset.py`, re-exported the 153 release packages to byte-identical `events.jsonl` (11,100 lines, SHA-256 `0db3662a6d374f64bd1044f0fbb55ef94a1f4e753827e698892d2742250a9b65`) and `runs.jsonl` (120 lines, SHA-256 `5f51c6e5139d35210ecfdbf01bdcb793b6e2c2e7855a60cfb08126d6c0ed30fe`).

## What is not claimed

Only Tetragon 1.8.0 was evaluated. The adapter interface and the porting checklist have not been exercised with any other sensor or version. The harness (`harness/`) still uses the frozen v1.0.0 scorer. No live event in the study produced a misattributed (M) record; that class is exercised by the test cases and by injected record-level faults.
