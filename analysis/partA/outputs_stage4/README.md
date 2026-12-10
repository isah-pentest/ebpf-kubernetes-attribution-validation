# Part A stage 4: parent identifiers and ancestry records (exploratory)

| File | Produced by | Input |
|---|---|---|
| parent_check_filtered_copies.csv | `python3 -I check_parent_ids.py <dir> --csv ...` | filtered copies (`*.release.tar`, Zenodo archive) |
| parent_check_sealed_originals.csv | same script | sealed originals (`*.package.tar`; retained by the authors) |
| parent_chain_sealed_originals.csv | `python3 -I check_parent_chain.py <dir> --csv ...` | sealed originals |
| procfs_pids_sealed_originals.csv | `python3 -I check_procfs_pids.py <dir> --csv ...` | sealed originals |
| discriminators_report.txt, discriminators_panel.csv | `python3 -I inspect_discriminators.py <dir> --out ... --repo <repo> --panel '<regex>'` | sealed originals (metrics snapshots also exist in the filtered copies) |

The first two tables are identical in their counts. The ancestry table needs the non-witness records of the sealed originals,
which the filtered copies drop, so it cannot be reproduced from the public archive. The scripts only read the tar files.
`parent_check_release.csv` was renamed `parent_check_sealed_originals.csv` because its input was the sealed originals.
SHA-256 of the scripts and tables: see SHA256SUMS.txt and `../../../SHA256SUMS`.
