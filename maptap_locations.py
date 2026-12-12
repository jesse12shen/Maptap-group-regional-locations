"""MapTap location selection pipeline: which regions the game picked each month.

Usage:
    python3 maptap_locations.py HISTORY.csv [--out DIR] [--include-first-days]

Reads a MapTap history CSV (Date, Round N Location, ...), tags each day's five
locations with a country, region and subregion (e.g. East Asia), and counts per
month how many games featured each subregion. Your scores are not used.

The 1st of each month is left out by default (the group's special game day).
Pass --include-first-days to count it.

Output (in --out, default output/):
    locations.csv          one row per location shown, with country/region/subregion
    monthly_subregions.csv month x subregion: games, locations, share of games,
                           and the place names
    games_by_subregion_YYYY-MM.png  one chart per month
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
COUNTRY_FIXES = {
    "England": "United Kingdom", "Scotland": "United Kingdom", "Wales": "United Kingdom",
    "Northern Ireland": "United Kingdom", "UK": "United Kingdom",
    "Czech Republic": "Czechia", "Switzerland/Italy": "Switzerland",
    "USA/Canada": "USA", "Turkey": "Türkiye",
}
BLUE, GREY, INK, MUTED = "#257de0", "#c9ced6", "#1f2328", "#5b6470"


def country_of(location):
    parts = [p.strip() for p in str(location).split(",")]
    # "Nouméa, New Caledonia, France Overseas Territory" -> New Caledonia
    if parts[-1] == "France Overseas Territory" and len(parts) > 1:
        return parts[-2]
    return COUNTRY_FIXES.get(parts[-1], parts[-1])


def load_locations(path, include_first):
    df = pd.read_csv(path, parse_dates=["Date"])
    rows = [{"date": r["Date"], "round": i, "location": r[f"Round {i} Location"]}
            for _, r in df.iterrows() for i in range(1, 6)]
    locs = pd.DataFrame(rows)
    locs["first_of_month"] = locs["date"].dt.day == 1
    if not include_first:
        locs = locs[~locs["first_of_month"]]
    locs["month"] = locs["date"].dt.to_period("M").astype(str)
    locs["country"] = locs["location"].map(country_of)
    table = pd.read_csv(HERE / "country_regions.csv")
    locs = locs.merge(table, on="country", how="left")
    locs[["region", "subregion"]] = locs[["region", "subregion"]].fillna("Unmapped")
    locs["date"] = locs["date"].dt.date
    return df, locs.sort_values(["date", "round"])


def monthly(locs):
    games_in_month = locs.groupby("month")["date"].nunique()
    g = locs.groupby(["month", "subregion"])
    out = pd.DataFrame({
        "region": g["region"].first(),
        "games": g["date"].nunique(),
        "locations": g.size(),
        "places": g["location"].agg(lambda s: "; ".join(dict.fromkeys(s))),
    }).reset_index()
    out["games_in_month"] = out["month"].map(games_in_month)
    out["share_of_games"] = (out["games"] / out["games_in_month"]).round(3)
    return out.sort_values(["month", "games", "locations"], ascending=[True, False, False])


def plot_month(m, all_subregions, path):
    d = m.set_index("subregion").reindex(all_subregions)
    d["games"] = d["games"].fillna(0).astype(int)
    d = d.sort_values("games", ascending=True)
    n_games = int(m["games_in_month"].iloc[0])
    month_name = pd.Period(m["month"].iloc[0]).strftime("%B %Y")
    top = d.index[-1]

    fig, ax = plt.subplots(figsize=(7.5, 0.32 * len(d) + 1.6))
    colors = [BLUE if g > 0 else GREY for g in d["games"]]
    ax.barh(d.index, d["games"], color=colors, height=0.65)
    for y, g in enumerate(d["games"]):
        ax.text(g + 0.2, y, str(g), va="center", fontsize=9,
                color=INK if g else MUTED)
    ax.set_xlim(0, max(n_games, d["games"].max()) + 1.5)
    ax.axvline(n_games, color=MUTED, lw=0.8, ls=(0, (3, 3)))
    ax.text(n_games - 0.2, 0, f"all {n_games} games", color=MUTED, fontsize=8,
            va="center", ha="right")
    ax.set_xlabel("Games with at least one location there")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=9)
    ax.tick_params(axis="x", labelsize=8, colors=MUTED)
    fig.text(0.02, 0.985, f"{month_name}: {top} came up in "
             f"{int(d.loc[top, 'games'])} of {n_games} games",
             fontsize=12, weight="bold", color=INK, va="top")
    fig.text(0.02, 0.985 - 0.5 / fig.get_figheight(),
             "Each bar counts games that showed at least one location in that region. "
             "Grey: none this month.", fontsize=8.5, color=MUTED, va="top")
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.7 / fig.get_figheight()))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--out", default=str(HERE / "output"))
    ap.add_argument("--include-first-days", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    df, locs = load_locations(a.csv, a.include_first_days)
    summary = monthly(locs)
    locs.to_csv(out / "locations.csv", index=False)
    summary.to_csv(out / "monthly_subregions.csv", index=False)

    all_subregions = sorted(locs["subregion"].unique())
    for month, m in summary.groupby("month"):
        plot_month(m, all_subregions, out / f"games_by_subregion_{month}.png")

    days = pd.date_range(df["Date"].min(), df["Date"].max())
    missing = sorted(set(days.date) - set(df["Date"].dt.date))
    print("Missing dates:", ", ".join(map(str, missing)) or "none")
    if not a.include_first_days:
        firsts = sorted(df.loc[df["Date"].dt.day == 1, "Date"].dt.date)
        print("Left out (1st of month):", ", ".join(map(str, firsts)) or "none")
    unmapped = sorted(locs.loc[locs["subregion"] == "Unmapped", "country"].unique())
    if unmapped:
        print("Add these to country_regions.csv:", ", ".join(unmapped))
    for month, m in summary.groupby("month"):
        top = m.head(3)
        print(f"{month} ({int(m['games_in_month'].iloc[0])} games): " + ", ".join(
            f"{r.subregion} {r.games}" for r in top.itertuples()))


if __name__ == "__main__":
    main()
