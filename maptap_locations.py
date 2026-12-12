"""MapTap location selection pipeline: which regions the game picked each month.

Usage:
    python3 maptap_locations.py HISTORY.csv [--out DIR] [--include-first-days]

Reads a MapTap history CSV (Date, Round N Location, ...), tags each day's five
locations with a country, region and subregion (e.g. East Asia), and counts per
month how many games featured each subregion. Your scores are not used.

Difficulty comes from the round slot, which is the game's own rating: its final
score weights the rounds 1, 1, 2, 3, 3, so rounds 1-2 are easy, round 3 is
medium and rounds 4-5 are hard. The charts split each subregion's locations
into those three levels.

The 1st of each month is left out by default (the group's special game day).
Pass --include-first-days to count it.

Output (in --out, default output/):
    locations.csv          one row per location shown, with country/region/subregion
    monthly_subregions.csv month x subregion: games, locations (all, easy, medium,
                           hard), share of games, and the place names
    locations_by_subregion_YYYY-MM.png  one chart per month, colored by difficulty
    locations_by_subregion_all.png      the same chart for every month together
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
# Round slot -> difficulty, from the game's round weights (1, 1, 2, 3, 3).
DIFFICULTY = {1: "Easy", 2: "Easy", 3: "Medium", 4: "Hard", 5: "Hard"}
LEVELS = ["Easy", "Medium", "Hard"]
# One blue, light to dark, so the order easy -> hard shows in the color.
LEVEL_COLORS = {"Easy": "#84b9f3", "Medium": "#257de0", "Hard": "#0f4a96"}
INK, MUTED = "#1f2328", "#5b6470"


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
    locs["difficulty"] = locs["round"].map(DIFFICULTY)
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
        **{f"{lv.lower()}_locations": g["difficulty"].agg(lambda d, lv=lv: int((d == lv).sum()))
           for lv in LEVELS},
        "places": g["location"].agg(lambda s: "; ".join(dict.fromkeys(s))),
    }).reset_index()
    out["games_in_month"] = out["month"].map(games_in_month)
    out["share_of_games"] = (out["games"] / out["games_in_month"]).round(3)
    return out.sort_values(["month", "games", "locations"], ascending=[True, False, False])


def plot_difficulty(locs, all_subregions, title_period, n_games, path):
    """Horizontal stacked bars: locations per subregion, split easy/medium/hard."""
    d = (locs.groupby(["subregion", "difficulty"]).size().unstack(fill_value=0)
         .reindex(index=all_subregions, columns=LEVELS, fill_value=0))
    d["total"] = d[LEVELS].sum(axis=1)
    d = d.sort_values(["total", "Hard"], ascending=True)
    # Headline: the subregion whose locations were most often hard, among those
    # with enough locations to mean something. 2 of 5 rounds are hard, so 40% is
    # what an even spread would give.
    min_n = max(5, round(0.04 * d["total"].sum()))
    big = d[d["total"] >= min_n]
    share = (big["Hard"] / big["total"]).sort_values(kind="stable")
    hard_top = share.index[-1]

    fig, ax = plt.subplots(figsize=(7.5, 0.32 * len(d) + 2.0))
    left = pd.Series(0, index=d.index)
    for lv in LEVELS:
        ax.barh(d.index, d[lv], left=left, color=LEVEL_COLORS[lv], height=0.65,
                edgecolor="white", linewidth=1, label=lv)
        left = left + d[lv]
    for y, (tot, hard) in enumerate(zip(d["total"], d["Hard"])):
        label = f"{tot}  ({hard} hard)" if hard else str(tot)
        ax.text(tot + 0.3, y, label, va="center", fontsize=8.5,
                color=INK if tot else MUTED)
    ax.set_xlim(0, d["total"].max() * 1.22 + 1)
    ax.set_xlabel("Locations shown (5 a game: 2 easy, 1 medium, 2 hard)")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=9)
    ax.tick_params(axis="x", labelsize=8, colors=MUTED)
    ax.legend(ncol=3, loc="lower right", bbox_to_anchor=(1, 1.0), frameon=False,
              fontsize=8.5, handlelength=1.2, columnspacing=1.2)
    fig.text(0.02, 0.985, f"{title_period}: {hard_top} was hard in "
             f"{int(d.loc[hard_top, 'Hard'])} of its {int(d.loc[hard_top, 'total'])} "
             "locations", fontsize=12, weight="bold", color=INK, va="top")
    fig.text(0.02, 0.985 - 0.45 / fig.get_figheight(),
             f"{n_games} games. Rounds 1-2 count as easy, round 3 as medium, rounds 4-5 "
             "as hard (the game's own score weights).\nAn even spread would make 40% "
             f"of a region's locations hard. Headline counts regions with {min_n}+ "
             "locations.", fontsize=8.5, color=MUTED, va="top", linespacing=1.4)
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.95 / fig.get_figheight()))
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
    for month, m in locs.groupby("month"):
        plot_difficulty(m, all_subregions, pd.Period(month).strftime("%B %Y"),
                        m["date"].nunique(), out / f"locations_by_subregion_{month}.png")
    first, last = (pd.Period(x).strftime("%b %Y") for x in (locs["month"].min(),
                                                          locs["month"].max()))
    plot_difficulty(locs, all_subregions, f"{first} to {last}", locs["date"].nunique(),
                    out / "locations_by_subregion_all.png")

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
