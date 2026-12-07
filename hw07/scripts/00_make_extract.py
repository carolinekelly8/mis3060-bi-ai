"""HW7 Part A5: build data/growth_extract.csv from the Wildcat source CSVs (never from Power BI).

Usage (from the hw07/ folder, course venv active):
    python scripts/00_make_extract.py                                  # C:\\MIS3060\\Wildcat Capital Clean
    python scripts/00_make_extract.py "path/to/Wildcat Capital Clean"

Grain: one row per year x client tier x region (5 x 3 x 5 = 75 rows).
    region = dim_advisor[region], joined on the fact's advisor_id, the same relationship the
    Power BI model uses (fact_* [advisor_id] -> dim_advisor [advisor_id]).

Columns
    ending_aum     balance  AUM on the last snapshot of the year (December; snapshots are dated the 1st,
                            so this is 2024-12-01 for 2024). Mirrors [Ending AUM] (LASTNONBLANK).
    ending_aum_ly  balance  the same balance one year earlier. Blank for the first year. Mirrors [Ending AUM LY].
    net_flows      flow     Deposits - Withdrawals by txn_date over the calendar year. Mirrors [Net Flows].
    market_change  flow     ending_aum - ending_aum_ly - net_flows. Blank for the first year.
"""

import sys
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]                    # .../mis3060-bi-ai/hw07
DEFAULT_DATA = HW_DIR.parents[1] / "Wildcat Capital Clean"      # C:\MIS3060\Wildcat Capital Clean
OUT = HW_DIR / "data" / "growth_extract.csv"
EXPECTED_ROWS = 75                                              # 5 years x 3 tiers x 5 regions
KNOWN_TXN_TYPES = {"Deposit", "Withdrawal", "Advisory Fee", "Dividend", "Buy", "Sell"}


def find_csv(folder: Path, name: str) -> Path:
    """Accept name.csv or a re-downloaded 'name (1).csv'."""
    for candidate in (folder / f"{name}.csv", folder / f"{name} (1).csv"):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"{name}.csv not found in {folder}")


def load(folder: Path):
    snap = pd.read_csv(find_csv(folder, "fact_portfolio_snapshot"), parse_dates=["snapshot_date"])
    txn = pd.read_csv(find_csv(folder, "fact_transactions"), parse_dates=["txn_date"])
    client = pd.read_csv(find_csv(folder, "dim_client"))[["client_id", "client_tier"]]
    advisor = pd.read_csv(find_csv(folder, "dim_advisor"))[["advisor_id", "region"]]
    dates = pd.read_csv(find_csv(folder, "dim_date"), parse_dates=["date"])[["date", "year"]]

    def attach(df, date_col):
        # Year comes from dim_date and tier/region from the dimensions, as in Power BI.
        out = (df.drop(columns=[c for c in ("year", "month") if c in df.columns])
                 .merge(client, on="client_id", how="left", validate="many_to_one")
                 .merge(advisor, on="advisor_id", how="left", validate="many_to_one")
                 .merge(dates, left_on=date_col, right_on="date", how="left", validate="many_to_one"))
        for col in ("client_tier", "region", "year"):
            n = out[col].isna().sum()
            if n:
                raise ValueError(f"{n} {date_col} rows have no {col}: a key is missing from its dimension")
        return out

    return attach(snap, "snapshot_date"), attach(txn, "txn_date"), dates


def ending_balances(snap: pd.DataFrame) -> pd.DataFrame:
    """[Ending AUM] per year x tier x region: the AUM on that cell's own last snapshot date."""
    keys = ["year", "client_tier", "region"]
    last = snap.groupby(keys)["snapshot_date"].transform("max")
    end = snap[snap["snapshot_date"] == last]
    out = end.groupby(keys).agg(ending_aum=("aum", "sum"), last_snapshot=("snapshot_date", "max")).reset_index()
    # The spec asks for the December snapshot. A cell whose last snapshot is not December would no
    # longer add up to the firm total, so stop rather than fall back silently. (Claude Code review, item 2)
    not_dec = out[out["last_snapshot"].dt.month != 12]
    if len(not_dec):
        raise SystemExit(f"ERROR: {len(not_dec)} cells have no December snapshot:\n{not_dec.to_string(index=False)}")
    return out.drop(columns="last_snapshot")


def main():
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DATA
    print(f"pandas {pd.__version__} | data: {data_dir}")
    snap, txn, dates = load(data_dir)

    years = sorted(dates["year"].unique())
    years = [y for y in years if y in set(snap["year"])]            # years that have snapshots
    grid = pd.MultiIndex.from_product(
        [years, sorted(snap["client_tier"].unique()), sorted(snap["region"].unique())],
        names=["year", "client_tier", "region"]).to_frame(index=False)

    end = ending_balances(snap)
    ly = end.assign(year=end["year"] + 1).rename(columns={"ending_aum": "ending_aum_ly"})

    # Only Deposit/Withdrawal are flows. Stop if an unexpected type appears (e.g. a new spelling),
    # so flows can't be dropped without a message. (Claude Code review, item 4)
    unknown = set(txn["txn_type"].dropna().unique()) - KNOWN_TXN_TYPES
    if unknown:
        raise SystemExit(f"ERROR: unexpected txn_type value(s) {sorted(unknown)}; update KNOWN_TXN_TYPES or the data")
    flows = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    flows["signed"] = flows["amount"].where(flows["txn_type"] == "Deposit", -flows["amount"])
    flows = flows.groupby(["year", "client_tier", "region"])["signed"].sum().rename("net_flows").reset_index()

    df = (grid.merge(end, how="left").merge(ly, how="left").merge(flows, how="left"))
    df["net_flows"] = df["net_flows"].fillna(0.0)                  # a cell with no deposits/withdrawals
    first = df["year"] == min(years)
    df.loc[first, "ending_aum_ly"] = pd.NA                           # no prior year in the data
    df["market_change"] = df["ending_aum"] - df["ending_aum_ly"] - df["net_flows"]
    df.loc[first, "market_change"] = pd.NA

    # Fail loudly (exit 1, no CSV written) instead of only warning. (Claude Code review, item 1)
    if len(df) != EXPECTED_ROWS:
        raise SystemExit(f"ERROR: expected {EXPECTED_ROWS} rows, got {len(df)}")
    blanks = (df["ending_aum"].isna() | (~first & df["ending_aum_ly"].isna())).sum()
    if blanks:
        raise SystemExit(f"ERROR: {blanks} rows have a blank balance")

    OUT.parent.mkdir(exist_ok=True)
    df.to_csv(OUT, index=False, float_format="%.2f")
    print(f"Wrote {OUT.relative_to(HW_DIR)} ({len(df)} rows)")

    # Sanity check: the firm-level 2024 totals should equal the HW6 measures.
    y = df[df["year"] == max(years)]
    print(f"{max(years)} firm: ending_aum {y.ending_aum.sum():,.2f} | ending_aum_ly {y.ending_aum_ly.sum():,.2f} | "
          f"net_flows {y.net_flows.sum():,.2f} | market_change {y.market_change.sum():,.2f}")


if __name__ == "__main__":
    main()
