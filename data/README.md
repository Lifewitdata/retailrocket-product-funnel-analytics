# data/ — raw data lives here after you download it. It is NOT committed.

## How to download (Kaggle, the source of truth)

1. Open https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset
   and accept the dataset terms on that page (free Kaggle account needed).
2. Install the Kaggle CLI and download:
   ```bash
   pip install kaggle
   kaggle datasets download -d retailrocket/ecommerce-dataset -p data
   unzip data/ecommerce-dataset.zip -d data
   ```
   Total download is about 987.5 MB.

## Files you should end up with

| File | Rows (excluding header) | Size |
| --- | --- | --- |
| `events.csv` | 2,756,101 | ~90 MB |
| `item_properties_part1.csv` | 10,999,999 | ~484 MB |
| `item_properties_part2.csv` | 9,275,903 | ~409 MB |
| `category_tree.csv` | 1,669 | ~14 KB |

## Row-count checks (run these before you trust any result)

```bash
wc -l data/events.csv                # expect 2,756,102 (rows + header)
wc -l data/item_properties_part1.csv # expect 11,000,000
wc -l data/item_properties_part2.csv # expect 9,275,904
wc -l data/category_tree.csv         # expect 1,670
head -1 data/events.csv              # timestamp,visitorid,event,itemid,transactionid
```

If any count differs, stop: either the download is incomplete or the
mirror you used is not the Kaggle file. Do not run the notebook on a
partial file and do not paste numbers from a partial run into the README.

## Public mirror (no Kaggle login) — verified 2026-12-03

The same four files are mirrored on Hugging Face at
`DanielKiani/RetailRocket-Recommender-Data`. The events and category
files downloaded from that mirror on 2026-12-03 matched the Kaggle
description exactly (2,756,101 events; 1,669 category rows; item
properties 20,275,902 rows in total), so the analysis in this repo was
run on that mirror copy. The Kaggle page above is still the source of
truth: if the mirror and Kaggle ever disagree, trust Kaggle and say so.

Direct file URLs on the mirror (resolve/main path):
- `.../data/RetailRocket-Recommender-Data/data/events.csv`
- `.../data/RetailRocket-Recommender-Data/data/category_tree.csv`
- `.../data/RetailRocket-Recommender-Data/data/item_properties_part1.csv`
- `.../data/RetailRocket-Recommender-Data/data/item_properties_part2.csv`

## After the run

The raw CSVs stay in this folder on your machine only. They are ignored
by git (see the root `.gitignore`). The committed results are in
`outputs/tables/` and `visuals/` — those are the numbers the notebook
actually computed, and they are what the Streamlit app reads.
