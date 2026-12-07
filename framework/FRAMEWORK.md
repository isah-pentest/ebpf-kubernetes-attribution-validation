# Attribution-validation framework: scorer specification (v1.1)

Status: describes what `framework/scorer/attrib_scorer.py` does, as read from its code and checked by the conformance vectors. It does not restate the experimental protocol (hosting arms, window length, block statistics, preregistered tests); those are defined in the article and in the frozen plan files of release v1.0.0.

Tested instance: Tetragon 1.8.0 in a kind cluster, contract v1.0. No other sensor or version has been evaluated. Everything below about other sensors is a design statement, not a result.

## 1. Inputs

| Input | Format | Schema |
|---|---|---|
| Ground truth | JSONL, one line per intended event: `nonce`, `location`, `event_type`, `identity` (namespace, pod_name, pod_uid, container_id, container_name); optional `verified`, `oracle_subset`, `expected_pids` | `schemas/truth_line.schema.json` |
| Records | JSONL of raw sensor export lines collected inside the collection window | adapter-defined |
| Late records | optional JSONL of records that arrived after the window | adapter-defined |
| Contract | JSON naming the record key, the nonce, binary and pod fields, the five identity paths, the witness binary and container-ID normalisation | `schemas/contract.schema.json` |

Nonces must be unique in the ground truth (a collision stops the scorer).

## 2. What counts as an observation

A record is an observation of an event when all of these hold:
1. The adapter finds in the record an event body under the contracted record key.
2. The body's binary field equals the contract's witness binary.
3. The event's nonce occurs as a substring of the body's nonce field (the arguments text).

Records that carry a nonce under the contracted key but whose binary is not the witness (for example the controller's own `kubectl`, `curl` or `grep`) are counted as `controller_records` and never scored. Records under a lifecycle key (for example `process_exit`) from the witness are counted as `lifecycle_records` and never scored. A record carrying more than one nonce sets the flag `multi_nonce_record` for each, when it comes from the witness.

## 3. Record classes

For each observation of a verified event:
- `U` (unattributed) if the body has no pod object (`host_level`), or any of the five identity fields is missing or empty (`missing_field`);
- `C` (correct) if all five identity fields equal the ground truth;
- `M` (misattributed) otherwise; `matches_location` names the ground-truth location whose identity the record matches, or `unknown`.

Container IDs are compared after the normalisation in the contract (strip the runtime prefix, lowercase; an optional minimum prefix-match length).

## 4. Event classes and flags

| Class | Meaning |
|---|---|
| `X` | event not verified as executed: excluded from the verified count N |
| `L` | verified, no observation in the window (`late_only` if one arrived late) |
| `M` | verified, at least one observation is M |
| `U` | verified, no M, at least one U and no C |
| `C` | verified, otherwise |

Flags: `duplicate` (more than one observation), `contradiction` (C and M), `incomplete_duplicate` (C and U), `late_only`, `multi_nonce_record`.

## 5. Metrics

With N = C + M + U + L: fidelity F = C/N; recovery = (C+M+U)/N; conditional accuracy = C/(C+M+U); rates of M, U, L and of contradiction over N; verification rate = N/(N+X); F′ = C/(N+X); PID consistency over the checks evaluated on the oracle subset. A metric with a zero denominator is null.

## 6. Framework-level versus instance-bound

| Framework-level (in the scorer code) | Instance-bound (in the contract or the adapter) |
|---|---|
| Classes C, M, U, L, X and the event rule | Record key `process_exec`, lifecycle key `process_exit` |
| Nonce-substring matching and uniqueness check | Nonce carried in `process.arguments` |
| Witness-binary filter, controller and lifecycle counting | Witness binary `/witness` |
| Five identity fields and their equality rule | Paths `process.pod.*` for the five fields |
| Flags, metrics, output formats | Container-ID normalisation settings |
| | Record envelope (top-level event key) and dotted-path access: the adapter |

Not captured here and bound to the tested version: the Tetragon 1.8.0 findings (parent-field presence, export hold) and the collection window derived from its event-cache retry bound.

## 7. Adapter interface

An adapter provides `split(record) -> (record_key, body) | None` and `get(body, dotted_path)`. The default `JsonEnvelopeAdapter` handles one JSON object per record with the event key at the top level, the shape of Tetragon 1.8.0 export lines. An adapter changes only how records are read. It cannot change the classes or the event rule. A sensor that does not place a nonce-bearing text field in its records, or does not expose pod and container identity, cannot be scored by this design without further work.

## 8. Porting to another sensor or version (untested procedure)

1. Capture real records and confirm field meanings from the sensor's own documentation for that version.
2. Write a contract that validates against `schemas/contract.schema.json`.
3. If the record shape differs from section 7, write an adapter (`framework/scorer/adapter_template.py`).
4. Write conformance vectors for that shape, in the formats of `conformance/`, covering each class, each flag and the controller, lifecycle and late cases.
5. Check that the vectors pass and that deliberately broken scorers (for example one that ignores pod UID) fail.
6. Run the study protocol with a new freeze. Do not pool the data with other sensors or versions.

## 9. Verification

- `conformance/check_conformance.py`: 26 vectors for the v1.0 contract.
- `tools/regression_compare.py`: frozen and candidate scorer must give byte-identical per-event output and identical summary apart from `scorer_sha256`.
- The unchanged v1.0.0 test file (26 cases, 4 mutants, nonce collision, end-to-end, smoke records) must pass against this scorer (`tools/test_frozen_on_candidate.py`).

## 10. Known limits

- One sensor and one version tested. Whether the design transfers is untested.
- The five identity fields are fixed in the code, not in the contract.
- In the study data no live event produced an M record. The M class is exercised by the test cases and by injected record-level faults only.
- The nonce is matched as a substring, so a nonce embedded in a longer text is accepted; ground-truth nonces are 32 hexadecimal characters in the test cases.

## 11. Relation to release v1.0.0

Nothing under `harness/` or `freeze/` changes: the frozen scorer, contract, tests and hash lists of v1.0.0 remain byte-identical, so `reproduce.sh` verifies the published study exactly as before. The refactored scorer is a separate file, `framework/scorer/attrib_scorer.py`: record-format access is moved into `JsonEnvelopeAdapter` and there is a new option `--adapter`. For contract v1.0 it gives the same per-event output and the same summary (apart from the scorer's own hash) as the v1.0.0 scorer, as checked by `tools/regression_compare.py`, by the unchanged v1.0.0 test file and by the conformance vectors.

To run the unchanged v1.0.0 test file against the refactored scorer, use `tools/test_frozen_on_candidate.py`.
