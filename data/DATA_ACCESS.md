# Data access

The LUMS Energy Institute publishes REWD-P in three parts. The electricity archive contains meter readings, the workbook describes the homes and the weather archive covers their cities.

## Original sources

| Component | Source |
|---|---|
| Dataset description | [LUMS REWD-P page](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html) |
| Electricity archive | [Electricity ZIP](https://web.lums.edu.pk/~eig/gallery/datasets/rewdp/rewdp_dataset.zip) |
| Weather archive | [Weather ZIP](https://web.lums.edu.pk/~eig/gallery/datasets/rewdp/weather_dataset.zip) |
| Household metadata | [Metadata workbook](https://web.lums.edu.pk/~eig/gallery/datasets/rewdp/metadata_ultimate.xlsx) |
| Project background | [FAIR Forward catalogue](https://fair-forward.github.io/datasets/projects/ui_54-promoting_energy_conservation_and_market_analysis/) |

The [source lock](rewdp_sources.json) records the filenames, URLs, byte counts, and SHA-256 values verified for the project's copy of the release. The [dataset report](../docs/REWD_P_Dataset_and_Selection_Report.md) contains the recorded row-level findings and interpretation limits.

## Set up a local copy

Run the setup command from the repository root with Python 3.11 or newer.

```sh
python scripts/setup_rewdp.py
```

The [setup command](../scripts/setup_rewdp.py) downloads about 531 MB into `data/raw/rewdp/` and verifies the byte counts, SHA-256 values, and archive integrity. It reuses verified files on subsequent runs. Keep the archives intact and read their members in place. The original files and the generated inventory are excluded by [.gitignore](../.gitignore).

For manual setup, save `rewdp_dataset.zip`, `weather_dataset.zip`, and `metadata_ultimate.xlsx` under `data/raw/rewdp/`. Then run local verification.

```sh
python scripts/setup_rewdp.py --local-only
```

If a download fails, the next run reuses completed files. If verification fails for an existing file, move that file out of `data/raw/rewdp/` before retrying. If the publisher provides different bytes, investigate the release change before updating the pinned checksums.

## Inspect the local inventory

On success, the command writes `data/rewdp_inventory.json` with source provenance, verification time in UTC, download times observed by the setup, CSV member paths and counts, and workbook sheet names. The command reports differences from the electricity and weather archive counts in the dataset report. CSV member counts include duplicates and do not establish the household count.

Preserve the original files and keep derived results separate. Public download access does not establish redistribution rights.

Use the [preprocessing guide](../docs/REWD_P_Preprocessing.md) to generate and verify the cleaned Parquet release from these inputs.

Confirm units, clock conventions, and channel meanings before interpreting weather-linked measurements or calculating energy totals. Follow [CONVENTIONS.md](../CONVENTIONS.md) for evidence, privacy, and reproducibility rules.
