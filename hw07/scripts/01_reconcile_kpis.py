"""HW7 Part D: reconcile the Growth Drivers / Segment Detail KPIs with an independent pandas calculation.
Extends hw06/scripts/01_reconcile_measures.py (same loading rules, DAX patterns, columns and tolerances)
with a region filter, Market Change, and the extract check. Drafted by Claude; reviewed with Claude Code
(findings and changes recorded in README.md, "Claude Code review findings").

Usage (from the hw07/ folder, course venv active):
    python scripts/01_reconcile_kpis.py                       # C:\\MIS3060\\Wildcat Capital Clean
    python scripts/01_reconcile_kpis.py "path/to/Wildcat Capital Clean"
    python scripts/01_reconcile_kpis.py --write-dax           # (re)write scripts/export_values.dax and stop

Inputs
    Wildcat Capital Clean CSVs  - the source data (never anything exported from Power BI)
    reports/powerbi_values.csv  - measure, slice, value; exported with scripts/export_values.dax
    data/growth_extract.csv     - for the extract check
Outputs
    reports/pandas_values.csv       every pandas value
    reports/kpi_reconciliation.csv  measure, slice, powerbi_value, pandas_value, abs_diff, match
    reports/extract_check.csv       2024 extract rows summed to tier / region vs the reconciliation rows

Slice labels (must match the "slice" column in powerbi_values.csv):
    2020, 2024           dim_date[year]
    2024|HNW             dim_date[year] = 2024 and dim_client[client_tier] = "HNW"   (likewise Retail, UHNW)
    2024|Northeast       dim_date[year] = 2024 and dim_advisor[region] = "Northeast" (likewise each region)
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]                 # .../mis3060-bi-ai/hw07
REPORTS = HW_DIR / "reports"
EXTRACT = HW_DIR / "data" / "growth_extract.csv"
DAX_OUT = HW_DIR / "scripts" / "export_values.dax"
DEFAULT_DATA = HW_DIR.parents[1] / "Wildcat Capital Clean"

YEAR = 2024
PAGE2_TIER = "UHNW"          # <-- the tier whose Page 2 cards you reconcile (your choice: HNW, Retail or UHNW)
TIERS = ["HNW", "Retail", "UHNW"]
REGIONS = ["Mid-Atlantic", "Midwest", "Northeast", "Southeast", "West"]

CURRENCY_TOL, RATIO_TOL, COUNT_TOL = 0.01, 0.0001, 0          # same as Assignment 6
# The extract is written to 2 decimals and the check sums 3-5 rounded cells, so rounding alone can
# reach about $0.025. The extract check (only) uses $0.05. (Claude Code review, item 4)
EXTRACT_TOL = 0.05
EXTRACT_ROWS = 75                                               # 5 years x 3 tiers x 5 regions
# Rows that must be blank on both sides; anywhere else a blank fails. (Claude Code review, item 3)
EXPECTED_BLANK = {("Ending AUM LY", "2020"), ("Market Change", "2020")}
CURRENCY_MEASURES = {"Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "Avg AUM per Client"}
COUNT_MEASURES = {"Ending Clients"}
TEXT_MEASURES = {"Alpha Signal"}


# --------------------------------------------------------------------------- loading
def find_csv(folder: Path, name: str) -> Path:
    for candidate in (folder / f"{name}.csv", folder / f"{name} (1).csv"):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"{name}.csv not found in {folder}")


def load(folder: Path):
    snap = pd.read_csv(find_csv(folder, "fact_portfolio_snapshot"), parse_dates=["snapshot_date"])
    fees = pd.read_csv(find_csv(folder, "fact_fees"), parse_dates=["fee_date"])
    txn = pd.read_csv(find_csv(folder, "fact_transactions"), parse_dates=["txn_date"])
    client = pd.read_csv(find_csv(folder, "dim_client"))[["client_id", "client_tier"]]
    advisor = pd.read_csv(find_csv(folder, "dim_advisor"))[["advisor_id", "region"]]
    dates = pd.read_csv(find_csv(folder, "dim_date"), parse_dates=["date"])
    cal = dates[["date", "year", "month"]]

    def attach(df, date_col):
        # Year/month from dim_date, tier from dim_client, region from dim_advisor via the fact's advisor_id
        out = (df.drop(columns=[c for c in ("year", "month") if c in df.columns])
                 .merge(client, on="client_id", how="left", validate="many_to_one")
                 .merge(advisor, on="advisor_id", how="left", validate="many_to_one")
                 .merge(cal, left_on=date_col, right_on="date", how="left", validate="many_to_one"))
        for col in ("year", "client_tier", "region"):
            if out[col].isna().any():
                raise ValueError(f"{out[col].isna().sum()} {date_col} rows have no {col}")
        return out

    return attach(snap, "snapshot_date"), attach(fees, "fee_date"), attach(txn, "txn_date"), dates


# --------------------------------------------------------------------------- slices
class Slice:
    """A filter context: a dim_date window plus optional tier and region filters."""

    def __init__(self, label, dates, tier=None, region=None):
        self.label, self.dates, self.tier, self.region = label, pd.DatetimeIndex(dates), tier, region

    def rows(self, df, date_col):
        out = df[df[date_col].isin(self.dates)]
        if self.tier is not None:
            out = out[out["client_tier"] == self.tier]
        if self.region is not None:
            out = out[out["region"] == self.region]
        return out

    def shifted(self, dim_dates, years=0):
        """SAMEPERIODLASTYEAR: shift every visible date, keep those that exist in dim_date."""
        moved = self.dates + pd.DateOffset(years=years)
        return Slice(self.label, moved[moved.isin(dim_dates)], self.tier, self.region)

    def dax_filters(self):
        f = []
        if self.label[:4].isdigit():
            f.append(f"dim_date[year] = {self.label[:4]}")
        if self.tier:
            f.append(f'dim_client[client_tier] = "{self.tier}"')
        if self.region:
            f.append(f'dim_advisor[region] = "{self.region}"')
        return f


def make_slices(dates):
    d = dates["date"]
    in_year = lambda y: d[dates["year"] == y]
    s = {str(y): Slice(str(y), in_year(y)) for y in (2020, YEAR)}
    for t in TIERS:
        s[f"{YEAR}|{t}"] = Slice(f"{YEAR}|{t}", in_year(YEAR), tier=t)
    for r in REGIONS:
        s[f"{YEAR}|{r}"] = Slice(f"{YEAR}|{r}", in_year(YEAR), region=r)
    return s


# --------------------------------------------------------------------------- measures (same patterns as HW6)
def safe_div(a, b):
    if a is None or b is None or pd.isna(a) or pd.isna(b) or b == 0:
        return np.nan
    return a / b


class Measures:
    def __init__(self, snap, fees, txn, dates):
        self.snap, self.fees, self.txn = snap, fees, txn
        self.dim_dates = pd.DatetimeIndex(dates["date"])

    def _last(self, s):
        r = s.rows(self.snap, "snapshot_date")
        return r if r.empty else r[r["snapshot_date"] == r["snapshot_date"].max()]

    def total_fees(self, s):
        r = s.rows(self.fees, "fee_date")
        return r["amount"].sum() if len(r) else np.nan

    def net_flows(self, s):
        r = s.rows(self.txn, "txn_date")
        r = r[r["txn_type"].isin(["Deposit", "Withdrawal"])]
        if r.empty:
            return np.nan
        return r.loc[r.txn_type == "Deposit", "amount"].sum() - r.loc[r.txn_type == "Withdrawal", "amount"].sum()

    def ending_aum(self, s):
        r = self._last(s)
        return r["aum"].sum() if len(r) else np.nan

    def ending_clients(self, s):
        r = self._last(s)
        return r["client_id"].nunique() if len(r) else np.nan

    def avg_aum_per_client(self, s):
        return safe_div(self.ending_aum(s), self.ending_clients(s))

    def ending_aum_ly(self, s):
        return self.ending_aum(s.shifted(self.dim_dates, years=-1))

    def aum_yoy(self, s):
        ly = self.ending_aum_ly(s)
        return safe_div(self.ending_aum(s) - ly, ly)

    def market_change(self, s):
        """(Ending AUM - Ending AUM LY) - Net Flows; blank when there is no prior year (as the guarded DAX)."""
        ly = self.ending_aum_ly(s)
        if pd.isna(ly):
            return np.nan
        nf = self.net_flows(s)
        return self.ending_aum(s) - ly - (0 if pd.isna(nf) else nf)

    def organic_growth(self, s):
        return safe_div(self.net_flows(s), self.ending_aum_ly(s))

    def fee_yield_bps(self, s):
        aum = s.rows(self.snap, "snapshot_date")["aum"].sum()
        return safe_div(self.total_fees(s) * 12 * 10_000, aum)

    def weighted_alpha(self, s):
        r = self._last(s)
        r = r[(r["is_return_suspect"] != 1) & r["active_alpha_ytd"].notna()]
        return safe_div((r["aum"] * r["active_alpha_ytd"]).sum(), r["aum"].sum())

    def alpha_signal(self, s):
        a = self.weighted_alpha(s)
        if pd.isna(a):
            return ""
        return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


MEASURE_FUNCS = {
    "Ending AUM": "ending_aum", "Ending AUM LY": "ending_aum_ly", "AUM YoY %": "aum_yoy",
    "Net Flows": "net_flows", "Market Change": "market_change", "Organic Growth Rate": "organic_growth",
    "Ending Clients": "ending_clients", "Avg AUM per Client": "avg_aum_per_client",
    "Fee Yield (bps)": "fee_yield_bps", "AUM-Weighted Alpha": "weighted_alpha", "Alpha Signal": "alpha_signal",
}

PAGE1_CARDS = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate"]
SPLIT = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change"]
PAGE2_CARDS = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
               "AUM-Weighted Alpha", "Alpha Signal"]


def coverage():
    plan = [(str(YEAR), m) for m in PAGE1_CARDS]
    plan += [("2020", m) for m, _ in sorted(EXPECTED_BLANK)]                 # must be blank, not the balance
    plan += [(f"{YEAR}|{t}", m) for t in TIERS for m in SPLIT]
    plan += [(f"{YEAR}|{r}", m) for r in REGIONS for m in SPLIT]
    plan += [(f"{YEAR}|{PAGE2_TIER}", m) for m in PAGE2_CARDS if m not in SPLIT]
    return plan


# --------------------------------------------------------------------------- DAX export (generated from coverage)
def write_dax(slices):
    def row(m, lbl):
        f = slices[lbl].dax_filters()
        val = f"[{m}]" if m in TEXT_MEASURES else f"[{m}] * 1"
        expr = f"CALCULATE ( {val}, {', '.join(f)} )" if f else val
        return f'    ROW ( "measure", "{m}", "slice", "{lbl}", "value", {expr} )'

    plan = coverage()
    num = [row(m, s) for s, m in plan if m not in TEXT_MEASURES]
    txt = [row(m, s) for s, m in plan if m in TEXT_MEASURES]
    text = ("// HW7 Part D: export every Power BI value the reconciliation needs (generated by 01_reconcile_kpis.py).\n"
            "// Run in DAX query view. Run each query on its own, copy both result grids under ONE\n"
            "// measure,slice,value header, and save as reports/powerbi_values.csv.\n"
            "// \"* 1\" strips the display format so numbers come out raw (and keeps blanks blank).\n\n"
            f"// ---- Query 1: numeric measures ({len(num)} rows)\nEVALUATE\nUNION (\n" + ",\n".join(num) + "\n)\n\n"
            f"// ---- Query 2: text measures ({len(txt)} rows)\nEVALUATE\n"
            + (txt[0] if len(txt) == 1 else "UNION (\n" + ",\n".join(txt) + "\n)") + "\n")
    DAX_OUT.write_text(text, encoding="utf-8")
    print(f"Wrote {DAX_OUT.relative_to(HW_DIR)} ({len(num)} + {len(txt)} rows)")


# --------------------------------------------------------------------------- Power BI side (as HW6)
def parse_number(x):
    if pd.isna(x):
        return np.nan
    t = str(x).strip()
    if t == "" or t.lower() in {"nan", "(blank)", "blank"}:
        return np.nan
    neg = t.startswith("(") and t.endswith(")")
    t = t.strip("()").replace("$", "").replace(",", "").replace(" ", "")
    pct = t.endswith("%")
    v = float(t.rstrip("%"))
    v = v / 100 if pct else v
    return -v if neg else v


def read_powerbi(path):
    pbi = pd.read_csv(path, sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    pbi.columns = [c.strip().strip("[]").split("[")[-1].strip("]").lower() for c in pbi.columns]
    missing = {"measure", "slice", "value"} - set(pbi.columns)
    if missing:
        raise ValueError(f"{path.name} is missing column(s): {sorted(missing)}")
    for c in ("measure", "slice"):
        pbi[c] = pbi[c].str.strip()
    return pbi[["measure", "slice", "value"]]


def reconcile(pandas_df, pbi):
    dupes = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
    if len(dupes):
        print(f"ERROR: {len(dupes)} duplicate measure/slice rows in powerbi_values.csv:\n{dupes.to_string(index=False)}")
        sys.exit(1)
    rec = pandas_df.merge(pbi.rename(columns={"value": "powerbi_value"}), on=["measure", "slice"],
                          how="left", indicator=True)
    rec["exported"] = rec.pop("_merge") == "both"
    extra = pbi.merge(pandas_df, on=["measure", "slice"], how="left", indicator=True)
    extra = extra[extra["_merge"] == "left_only"]
    if len(extra):
        print(f"NOTE: {len(extra)} Power BI rows have no pandas twin:\n{extra[['measure', 'slice']].to_string(index=False)}")

    out = []
    for r in rec.itertuples(index=False):
        if not r.exported:
            out.append([r.measure, r.slice, np.nan, r.pandas_value, np.nan, False])
        elif r.measure in TEXT_MEASURES:
            pb = "" if pd.isna(r.powerbi_value) else str(r.powerbi_value).strip()
            out.append([r.measure, r.slice, pb, r.pandas_value, np.nan, pb == r.pandas_value])
        else:
            pb, pdv = parse_number(r.powerbi_value), float(r.pandas_value)
            tol = (CURRENCY_TOL if r.measure in CURRENCY_MEASURES
                   else COUNT_TOL if r.measure in COUNT_MEASURES else RATIO_TOL)
            if pd.isna(pb) and pd.isna(pdv):         # blank = blank only where a blank is expected
                out.append([r.measure, r.slice, pb, pdv, np.nan, (r.measure, r.slice) in EXPECTED_BLANK])
            elif pd.isna(pb) or pd.isna(pdv):
                out.append([r.measure, r.slice, pb, pdv, np.nan, False])
            else:
                diff = abs(pb - pdv)
                out.append([r.measure, r.slice, pb, pdv, diff, bool(diff <= tol)])
    return pd.DataFrame(out, columns=["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"])


# --------------------------------------------------------------------------- extract check (Part D3)
def extract_shape(full):
    """Shape of data/growth_extract.csv: 75 rows, one per year x tier x region, all members present,
    and the first year's LY / market change blank. (Claude Code review, item 1)"""
    keys = ["year", "client_tier", "region"]
    first = full["year"] == full["year"].min()
    checks = [
        ("row count", len(full), EXTRACT_ROWS, len(full) == EXTRACT_ROWS),
        ("duplicate year x tier x region keys", int(full.duplicated(keys).sum()), 0, not full.duplicated(keys).any()),
        ("tiers present", ", ".join(sorted(full["client_tier"].unique())), ", ".join(TIERS),
         sorted(full["client_tier"].unique()) == sorted(TIERS)),
        ("regions present", ", ".join(sorted(full["region"].unique())), ", ".join(REGIONS),
         sorted(full["region"].unique()) == sorted(REGIONS)),
        ("first-year ending_aum_ly blank", int(full.loc[first, "ending_aum_ly"].isna().sum()), int(first.sum()),
         bool(full.loc[first, "ending_aum_ly"].isna().all())),
        ("first-year market_change blank", int(full.loc[first, "market_change"].isna().sum()), int(first.sum()),
         bool(full.loc[first, "market_change"].isna().all())),
    ]
    return [["shape", name, "", "", got, want, np.nan, ok] for name, got, want, ok in checks]


def extract_check(rec):
    """Check the extract's shape, then sum its 2024 rows to tier and to region and compare them with the
    reconciliation rows. Every expected tier and region is compared, so a missing member fails."""
    full = pd.read_csv(EXTRACT)
    rows = extract_shape(full)
    ext = full[full["year"] == YEAR]
    col = {"Ending AUM": "ending_aum", "Ending AUM LY": "ending_aum_ly",
           "Net Flows": "net_flows", "Market Change": "market_change"}
    for dim, members in (("client_tier", TIERS), ("region", REGIONS)):
        sums = ext.groupby(dim)[list(col.values())].sum().reindex(members)     # missing member -> NaN -> fail
        for key, vals in sums.iterrows():
            for m, c in col.items():
                hit = rec[(rec.measure == m) & (rec.slice == f"{YEAR}|{key}")]
                for side in ("pandas_value", "powerbi_value"):
                    ref = float(hit[side].iloc[0]) if len(hit) and pd.notna(hit[side].iloc[0]) else np.nan
                    diff = abs(vals[c] - ref) if pd.notna(ref) and pd.notna(vals[c]) else np.nan
                    rows.append([dim, key, m, side.replace("_value", ""), vals[c], ref, diff,
                                 bool(pd.notna(diff) and diff <= EXTRACT_TOL)])
    out = pd.DataFrame(rows, columns=["dimension", "member", "measure", "compared_to",
                                      "extract_sum", "reconciliation_value", "abs_diff", "match"])
    out.to_csv(REPORTS / "extract_check.csv", index=False, float_format="%.10g")
    shape = out[out.dimension == "shape"]
    print(f"Extract shape: {int(shape.match.sum())}/{len(shape)} checks pass")
    if not shape.match.all():
        print(shape[~shape.match].to_string(index=False))
    for side, g in out[out.dimension != "shape"].groupby("compared_to"):
        print(f"Extract check vs {side}: {int(g.match.sum())}/{len(g)} match")
    return out


# --------------------------------------------------------------------------- main
def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    data_dir = Path(args[0]) if args else DEFAULT_DATA
    snap, fees, txn, dates = load(data_dir)
    slices = make_slices(dates)
    if "--write-dax" in sys.argv:
        write_dax(slices)
        return

    print(f"pandas {pd.__version__} | data: {data_dir} | Page 2 tier: {PAGE2_TIER}")
    m = Measures(snap, fees, txn, dates)
    pandas_df = pd.DataFrame([{"measure": meas, "slice": lbl,
                               "pandas_value": getattr(m, MEASURE_FUNCS[meas])(slices[lbl])}
                              for lbl, meas in coverage()])
    REPORTS.mkdir(exist_ok=True)
    pandas_df.to_csv(REPORTS / "pandas_values.csv", index=False)
    print(f"Wrote reports/pandas_values.csv ({len(pandas_df)} rows)")

    pbi_path = REPORTS / "powerbi_values.csv"
    if not pbi_path.exists():
        print("reports/powerbi_values.csv not found - run scripts/export_values.dax in Power BI, save the result, rerun.")
        rec = pandas_df.assign(powerbi_value=np.nan)
        extract_check(rec)
        sys.exit(1)

    result = reconcile(pandas_df, read_powerbi(pbi_path))
    result.to_csv(REPORTS / "kpi_reconciliation.csv", index=False, float_format="%.10g")
    n_ok = int(result["match"].sum())
    print(f"Wrote reports/kpi_reconciliation.csv: {len(result)} rows, {n_ok} match, {len(result) - n_ok} do not")
    ext = extract_check(result)
    if n_ok < len(result) or not ext["match"].all():
        print(result[~result["match"]].to_string(index=False))
        sys.exit(1)
    print("All rows match.")


if __name__ == "__main__":
    main()
