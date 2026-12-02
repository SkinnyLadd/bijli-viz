# Data access

REWD-P is published by the LUMS Energy Institute. The collection has three related components: household electricity measurements, household metadata, and city weather.

## Original sources

| Component | Source |
|---|---|
| Dataset description | [LUMS REWD-P page](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html) |
| Electricity archive | [Electricity ZIP](https://web.lums.edu.pk/~eig/gallery/datasets/rewdp/rewdp_dataset.zip) |
| Weather archive | [Weather ZIP](https://web.lums.edu.pk/~eig/gallery/datasets/rewdp/weather_dataset.zip) |
| Household metadata | [Metadata workbook](https://web.lums.edu.pk/~eig/gallery/datasets/rewdp/metadata_ultimate.xlsx) |
| Project background | [FAIR Forward catalogue](https://fair-forward.github.io/datasets/projects/ui_54-promoting_energy_conservation_and_market_analysis/) |

The [dataset report](../docs/REWD_P_Dataset_and_Selection_Report.md) contains the recorded inventory and interpretation limits. These source links identify the inputs; they are not a download script or evidence of a transfer in the current checkout.

## Local availability

This repository does not contain the dataset files, an acquisition manifest, or executable profiling code. Local dataset contents under `data/` are excluded by [.gitignore](../.gitignore). A repository clone therefore does not supply those inputs.

When working with actual data, preserve the original bytes and identify the source URL, filename, retrieval information, size, and checksum. Record only information established from the files or their source. Keep derived outputs distinguishable from original inputs. Public download access does not establish blanket redistribution rights.

Confirm units, clock conventions, and channel meanings before interpreting weather-linked measurements or calculating energy totals. Follow [CONVENTIONS.md](../CONVENTIONS.md) for evidence, privacy, and reproducibility rules.
