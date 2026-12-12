# MapTap group: regional locations

Counts which regions MapTap's daily locations came from each month, e.g. "In November, East Asia came up in 14 of 27 games". Scores aren't used.

## Run

```
pip install pandas matplotlib
python3 maptap_locations.py your-maptap-history.csv
```

The history CSV needs a `Date` column and `Round 1 Location` to `Round 5 Location`.

- The 1st of each month is left out by default (the group's special game day). Add `--include-first-days` to count it.
- `country_regions.csv` maps each country to a region and a subregion. If the script prints an unmapped country, add a row for it.
- Output goes to `output/`: `locations.csv` (one row per location shown), `monthly_subregions.csv` (games and locations per subregion per month, with place names) and one chart per month, `games_by_subregion_YYYY-MM.png`.
