# CLAUDE.md

Counts which regions MapTap's daily locations came from each month. The focus is the game's choice of locations, not player scores. See README.md for the data format and output.

## Run

```
pip install pandas matplotlib
python3 maptap_locations.py data/example/maptap-history.csv --out /tmp/maptap-out
```

There are no tests. To check a change, run the command above and compare `monthly_subregions.csv` with the copy at the repo root.

## Rules

- Difficulty is the round slot (1-2 easy, 3 medium, 4-5 hard, from the game's 1-1-2-3-3 score weights), never player scores.
- Leave out the 1st of each month by default (the group's special game day); `--include-first-days` counts it.
- Odd scores on special days, like the Oct 2, 2026 antipodes game, are real. Don't clean them out.
- Nov 2 and Nov 21, 2026 have no game in the example data. That gap is known, not a bug.
- When the script reports an unmapped country, add a row to `country_regions.csv` (country, region, subregion) instead of special-casing it in code. Spelling fixes for country names go in `COUNTRY_FIXES`.
- The repo is public, so anything committed under `data/` can be seen by anyone.
