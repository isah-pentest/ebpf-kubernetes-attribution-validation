# Clock-domain check of the export hold (exploratory, after unblinding)

`clock_domain_check.py` compares, for every scored event, the sensor's record time with the controller's issue and completion times stored in the same package. If the two clocks share a domain, record time lies between issue and completion; the margins bound the offset between the clocks (manuscript Sections 3.7 and 4.5). It is read-only and uses the standard library.

| Run | Input | Packages | Output |
|---|---|---|---|
| sealed | the sealed originals of the 120 attempt packages (the 60 scored runs of the 30 confirmatory blocks supply the events) | 120 verified against their `.package.sha256` files, 0 failed | `sealed/` |
| release | `attrib-evidence-release-v1.tar` (SHA-256 3630ce03...dd605), the filtered public copies | 120 verified against `release_manifest.jsonl` and `analysis/package_hashes`, 0 failed | `release/` |

Both runs give identical block tables: 7200 events in 30 blocks; smallest margin 1.37 ms (record time minus issue) and 3.23 ms (completion minus record time); no negative margin; 2640 events held more than 5 s satisfy the same inequalities. Each folder holds the summary (`clock_domain_summary.json`), the per-event file (`clock_domain_events.csv`) and the printed output.

Reproduce with the public archive:

    python3 analysis/partA/clock_domain/clock_domain_check.py --input attrib-evidence-release-v1.tar \
      --hashes-dir analysis/package_hashes --out /tmp/clockcheck_release

The script reports the digest of the archive and excludes any package that fails its hash check.
