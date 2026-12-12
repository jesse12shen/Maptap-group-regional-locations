# MapTap group: regional locations

Counts which parts of the world MapTap's daily locations came from each month, for example "In November, East Asia came up in 14 of 27 games".

## About the project

Our group plays MapTap, a daily geography game with five locations a day, in a WhatsApp group. This project looks at the game's choice of locations, not at anyone's scores: it tags each location with a country, region and subregion, then counts how many games each month featured each subregion and which places came up.

## Getting started

### Requirements

- Python 3.9 or newer
- pandas and matplotlib

```
pip install pandas matplotlib
```

### Usage

Run the script on a MapTap history CSV. To try it on the example data:

```
python3 maptap_locations.py data/example/maptap-history.csv
```

Options:

- `--out DIR` writes the results to `DIR` instead of `output/`.
- `--include-first-days` counts the 1st of each month, which is left out by default (the group's special game day).

The script prints any missing dates, the days it left out, any country it couldn't map, and the top three subregions for each month.

## Data

CSV files go in `data/`. `data/example/maptap-history.csv` is a real history from Sep 9 to Dec 10, 2026, with one row per day.

| Column | Meaning |
| --- | --- |
| `Date` | Game date, `YYYY-MM-DD` |
| `Score` | Final score for the day, out of 1,000 |
| `Round N Location` | Location shown in round N (1 to 5), e.g. `Kyoto, Japan` |
| `Round N Score` | Score for round N, 0 to 100 |
| `Round N Miss (km)` | Distance from the location, where recorded |

Only `Date` and the five `Round N Location` columns are needed for the location counts. On a normal day the final score weights the rounds 1, 1, 2, 3 and 3.

Notes on the example data:

- Nov 2 and Nov 21 are missing.
- Oct 2 was an antipodes game, the group's in-joke special day, so its scores don't follow the usual weighting. They are real, not errors.

## How it works

- **Country:** taken from the last part of the location name, with a few fixes (for example `England` becomes `United Kingdom`, and French overseas territories use the territory's name).
- **Region and subregion:** looked up in `country_regions.csv`, which maps each country to one of 21 subregions such as East Asia or Western Europe. If the script prints an unmapped country, add a row for it.
- **Monthly counts:** a game counts toward a subregion if at least one of its five locations is there.
- **Difficulty:** each location is rated by its round, using the game's own score weights (1, 1, 2, 3, 3): rounds 1 and 2 are easy, round 3 is medium, rounds 4 and 5 are hard. Scores aren't used, so the rating reflects where the game chose to put a place, not how well anyone did. An even spread would make 40% of a region's locations hard.

## Output

Results go to `output/` by default:

- `locations.csv`: one row per location shown, with its country, region and subregion.
- `monthly_subregions.csv`: games and locations per subregion per month (with easy, medium and hard location counts), and the place names.
- `locations_by_subregion_YYYY-MM.png`: one chart per month, with each subregion's locations split into easy, medium and hard.
- `locations_by_subregion_all.png`: the same chart for every month together.

## Getting help

Open an issue in this repository.

## License

This project is under the MIT License. See [LICENSE](LICENSE).
