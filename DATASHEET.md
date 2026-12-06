# Datasheet: eBPF process-attribution evidence (release copies)

## Composition
- 153 release packages: 120 attempts (E1 72, E2 36, E3 12) and 33 block-final packages, plus 30
  namespace-chain records (E1 and E2 blocks), `release_manifest.jsonl` (source and release SHA-256
  per package) and `release.sha256`.
- Each attempt package holds the plan, ground truth (`truth.jsonl`), the filtered sensor export inside
  the collection window, export arrival times, pod snapshots, sensor metrics, run summary and, for
  self-tests, the verdict inputs. Block-final packages hold the export collected at block end.
- Coded dataset (`events.jsonl`, `runs.jsonl`) and the label key are in the software repository.

## Collection
- Sensor: Tetragon 1.8.0 (event cache: 15 retries × 2 s). Cluster: kind v1.37.0 node image.
- Arms: frx-native (bare metal, kernel 7.0.0-38-generic), frx-hv (Hyper-V VM, 7.0.0-38-generic),
  WSL2 (6.18.58.1-microsoft-standard-WSL2), one workstation.
- Each scored run: 120 witnessed events (3 locations × 2 event types × 20), spacing 1 s, window 60 s;
  a fresh cluster per block; schedule, plans and condition order seeded and frozen before collection.
- Clock discipline and all departures from the protocol are listed in the deviation register
  (article supplement).

## Release filter and privacy
- Sealed packages are unchanged and kept by the authors. Public copies keep only witness records that
  carry a plan nonce, reduced to identity, PID, namespace, time, exec-ID and flag fields and a
  parent-present marker; all other process records (host processes, the controller's own commands)
  are dropped and only counted (`release_note.json` in each package). Pod snapshots keep names, UIDs,
  container and image IDs, phase and restarts; addresses removed. Metrics keep `tetragon_*` samples
  with non-workload binary labels folded to `other` and IPv4 addresses replaced.
- A copy was written only if its per-event scoring (class, flags, lifecycle count, PID checks) equals
  the original's (11,100 events) and a privacy scan (user and host names, IPv4 outside the cluster
  ranges, MAC addresses, home paths) finds nothing: 0 items in 153 packages and 30 chain records.

## Known differences from the sealed packages
Re-exporting the coded dataset from the release copies reproduces every field except:
1. `controller_records` (diagnostic count of the controller's nonce-carrying commands): 0, because
   the filter drops those records;
2. the three E3 F-meta self-test verdicts (metadata enrichment off): UNSUPPORTED instead of the live
   FAIL, because the verdict rule finds no identity field in a filtered export holding only
   un-enriched witness records. Both verdicts satisfy the pre-specified expectation (never PASS);
   the article reports the live verdict.

## Uses and limits
- Suitable for re-scoring, for evaluating other scorers or field contracts against the same ground
  truth, and for timing and enrichment diagnostics (export holds, parent-field presence).
- Not suitable for host-level forensics (non-witness records are removed). One workstation, one sensor
  version and one cluster version; results do not extend beyond these conditions.

## Licence
CC BY 4.0.
