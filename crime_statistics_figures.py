"""Generate the five figures in the Bangladesh crime statistics assignment.

Install: python -m pip install pandas openpyxl seaborn matplotlib
Run: python crime_statistics_figures.py Crime_Statistics_2021-2026_Complete.xlsx
"""

import argparse
import calendar
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import pandas as pd
import seaborn as sns

DATE = "Date Time"
UNIT = "Names of Unit"
TOTAL = "Total Cases"
RECOVERY = "Recovery Cases Total"
RECOVERY_FIELDS = [
    "Recovery Cases Arms Act", "Recovery Cases Explosive Act",
    "Recovery Cases Narcotics", "Recovery Cases Smuggling",
]
OTHER_FIELDS = [
    "Dacoity", "Robbery", "Murder", "Speedy Trial", "Riot",
    "Woman & Child Repression", "Kidnapping", "Police Assault",
    "Burglary", "Theft", "Other Cases",
]
BLUE, TEAL, RUST = "#264E73", "#087F79", "#9B472F"
CHANGE_LABEL = "Change in recorded cases, Jan–Oct 2026 vs. Jan–Oct 2025"


def save(fig, output, filename):
    sns.despine(fig=fig)
    fig.savefig(output / filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


def signed_bars(ax, changes, title):
    """Use the same color for increases and decreases across figures."""
    plot_data = changes.sort_values().rename("Change").rename_axis("Group").reset_index()
    plot_data["Direction"] = plot_data["Change"].gt(0).map(
        {True: "Increase", False: "Decrease"}
    )
    sns.barplot(
        data=plot_data, x="Change", y="Group", hue="Direction",
        dodge=False, palette={"Increase": TEAL, "Decrease": RUST},
        saturation=1, ax=ax,
    )
    if ax.get_legend() is not None:
        ax.get_legend().remove()
    ax.axvline(0, color=BLUE, linewidth=0.8)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.set(title=title, xlabel=CHANGE_LABEL, ylabel="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path, nargs="?",
                        default=Path("Crime_Statistics_2021-2026_Complete.xlsx"))
    parser.add_argument("--output-dir", type=Path, default=Path("crime_figures"))
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)

    data = pd.read_excel(args.workbook, sheet_name="Monthly Crime")
    data[DATE] = pd.to_datetime(data[DATE])
    data["Year"] = data[DATE].dt.year
    data["Month"] = data[DATE].dt.month
    national = data.loc[data[UNIT].eq("Total")].sort_values(DATE).copy()
    units = data.loc[data[UNIT].ne("Total")].copy()
    national["Outside recovery"] = national[TOTAL] - national[RECOVERY]

    # Use national totals once, and match January–October across years.
    annual = national.loc[national["Month"].le(10)].groupby("Year")[
        [TOTAL, RECOVERY, "Outside recovery", *OTHER_FIELDS, *RECOVERY_FIELDS]
    ].sum()
    sns.set_theme(style="whitegrid")
    count_format = StrMethodFormatter("{x:,.0f}")

    # Figure 1. Stacked national case counts.
    stacked = annual.rename(columns={RECOVERY: "Recovery cases"}).reset_index().melt(
        id_vars="Year", value_vars=["Recovery cases", "Outside recovery"],
        var_name="Case group", value_name="Cases",
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.histplot(
        data=stacked, x="Year", weights="Cases", hue="Case group",
        hue_order=["Recovery cases", "Outside recovery"],
        palette={"Recovery cases": TEAL, "Outside recovery": BLUE},
        multiple="stack", discrete=True, shrink=0.8, alpha=1, ax=ax,
    )
    for year, count in annual[TOTAL].items():
        ax.annotate(f"{count:,}", (year, count), xytext=(0, 5),
                    textcoords="offset points", ha="center", fontsize=10)
    ax.set(title="Recorded cases by year, January–October",
           xlabel="Year", ylabel="Recorded cases", xticks=annual.index,
           ylim=(0, annual[TOTAL].max() * 1.15))
    ax.yaxis.set_major_formatter(count_format)
    save(fig, output, "figure_1_year_over_year.png")

    # Figure 2. Observed monthly counts and a trailing 12-month average.
    national["Rolling mean"] = national[TOTAL].rolling(12, min_periods=12).mean()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    sns.lineplot(data=national, x=DATE, y=TOTAL, color="#849CB4",
                 label="Monthly count", ax=ax)
    sns.lineplot(data=national, x=DATE, y="Rolling mean", color=BLUE,
                 label="Trailing 12-month mean", ax=ax)
    low = national.loc[national[TOTAL].idxmin()]
    ax.annotate(f"{low[DATE]:%b %Y} low: {low[TOTAL]:,}",
                (low[DATE], low[TOTAL]), xytext=(-38, 18),
                textcoords="offset points", ha="right",
                arrowprops={"arrowstyle": "-", "color": BLUE})
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.yaxis.set_major_formatter(count_format)
    ax.set(title="Monthly recorded cases and 12-month moving average",
           xlabel="", ylabel="Recorded cases")
    save(fig, output, "figure_2_monthly_trend.png")

    # Figure 3. Compare each 2026 month with that calendar month in 2021–2025.
    by_month = national.pivot(index="Month", columns="Year", values=TOTAL)
    history = by_month.loc[:10, 2021:2025]
    recent = by_month.loc[:10, 2026]
    months = history.index.to_numpy()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.fill_between(months, history.min(axis=1).to_numpy(),
                    history.max(axis=1).to_numpy(), color="#DCE7EF",
                    label="2021–2025 range")
    sns.lineplot(x=months, y=history.median(axis=1).to_numpy(), color=BLUE,
                 linestyle="--", label="2021–2025 median", ax=ax)
    sns.lineplot(x=months, y=recent.to_numpy(), color=TEAL,
                 marker="o", label="2026", ax=ax)
    ax.set_xticks(months, [calendar.month_abbr[m] for m in months])
    ax.yaxis.set_major_formatter(count_format)
    ax.set(title="2026 against the historical range for each calendar month",
           xlabel="", ylabel="Recorded cases")
    save(fig, output, "figure_3_historical_comparison.png")

    # Figure 4. Separate scales make the smaller category changes readable.
    difference = annual.loc[2026] - annual.loc[2025]
    recovery_change = difference[RECOVERY_FIELDS].rename(
        index=lambda name: name.removeprefix("Recovery Cases ")
    )
    fig, axes = plt.subplots(2, 1, figsize=(10, 8),
                             gridspec_kw={"height_ratios": [1, 1.7]},
                             layout="constrained")
    signed_bars(axes[0], recovery_change, "Recovery subcategories")
    signed_bars(axes[1], difference[OTHER_FIELDS], "Categories outside recovery")
    save(fig, output, "figure_4_category_changes.png")

    # Figure 5. Group the individual unit rows and exclude the national total.
    unit_totals = units.loc[units["Month"].le(10)].groupby([UNIT, "Year"])[TOTAL].sum().unstack()
    unit_change = (unit_totals[2026] - unit_totals[2025]).rename(
        index={"Ralway Range": "Railway Range"}
    )
    fig, ax = plt.subplots(figsize=(10, 7))
    signed_bars(ax, unit_change, "Net change by reporting unit")
    save(fig, output, "figure_5_reporting_units.png")
    print(f"Saved five charts to {output.resolve()}")


if __name__ == "__main__":
    main()
