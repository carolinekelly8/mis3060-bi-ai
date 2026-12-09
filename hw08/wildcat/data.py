"""Load the Wildcat Capital Clean CSVs and build the two tables the app uses (no Streamlit here)."""
from pathlib import Path

import pandas as pd

# data.py sits in hw08/wildcat/, so go up one folder to hw08/ before going into data/
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"
KEYS = ["month", "client_tier", "advisor_id"]


def load_tables(data_dir=DATA_DIR):
    """Read the six CSVs (only the columns the app needs) into a dict of DataFrames."""
    columns = {
        "dim_advisor": ["advisor_id", "first_name", "last_name", "region"],
        "dim_client": ["client_id", "first_name", "last_name", "client_tier", "risk_profile"],
        "dim_benchmark": ["benchmark_id", "name"],
        "fact_portfolio_snapshot": [
            "client_id", "advisor_id", "benchmark_id", "snapshot_date", "aum", "return_ytd",
            "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"],
        "fact_fees": ["client_id", "advisor_id", "fee_date", "aum_basis", "amount"],
        "fact_transactions": ["client_id", "advisor_id", "txn_date", "txn_type", "amount"],
    }
    dates = {"fact_portfolio_snapshot": ["snapshot_date"], "fact_fees": ["fee_date"],
             "fact_transactions": ["txn_date"]}
    return {name: pd.read_csv(Path(data_dir) / f"{name}.csv", usecols=cols,
                              parse_dates=dates.get(name, False))
            for name, cols in columns.items()}


def _add_month_and_tier(fact, date_col, clients):
    """Add the first-of-month date and the client's tier to a fact table."""
    out = fact.merge(clients[["client_id", "client_tier"]], on="client_id", how="left",
                     validate="many_to_one")
    out["month"] = out[date_col].dt.to_period("M").dt.to_timestamp()
    return out


def _advisors(tables):
    """Advisor id, full name and region."""
    adv = tables["dim_advisor"].copy()
    adv["advisor"] = adv["first_name"] + " " + adv["last_name"]
    return adv[["advisor_id", "advisor", "region"]]


def build_monthly(tables):
    """One row per month x client tier x advisor (4,500 rows): balances, fees, flows, alpha parts."""
    clients = tables["dim_client"]

    snap = _add_month_and_tier(tables["fact_portfolio_snapshot"], "snapshot_date", clients)
    # Alpha parts: suspect returns contribute 0 to BOTH the numerator and the denominator
    good = snap["is_return_suspect"].eq(0)
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(good, 0.0)
    snap["alpha_den"] = snap["aum"].where(good, 0.0)
    balances = snap.groupby(KEYS, as_index=False).agg(
        aum=("aum", "sum"), clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"), alpha_den=("alpha_den", "sum"))

    fees = _add_month_and_tier(tables["fact_fees"], "fee_date", clients)
    fees = fees.groupby(KEYS, as_index=False).agg(fees=("amount", "sum"),
                                                  aum_basis=("aum_basis", "sum"))

    # Net flows = Deposits - Withdrawals only (both are stored as positive amounts)
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])]
    txn = _add_month_and_tier(txn, "txn_date", clients)
    txn["net_flows"] = txn["amount"].where(txn["txn_type"].eq("Deposit"), -txn["amount"])
    flows = txn.groupby(KEYS, as_index=False)["net_flows"].sum()

    # Outer joins: no fee or flow is lost if a group has no balance that month
    monthly = balances.merge(fees, on=KEYS, how="outer").merge(flows, on=KEYS, how="outer")
    numbers = ["aum", "clients", "alpha_num", "alpha_den", "fees", "aum_basis", "net_flows"]
    monthly[numbers] = monthly[numbers].fillna(0.0)
    monthly = monthly.merge(_advisors(tables), on="advisor_id", how="left", validate="many_to_one")
    monthly["year"] = monthly["month"].dt.year
    return monthly.sort_values(KEYS, ignore_index=True)


def client_snapshots(tables):
    """One row per client x month, with the names the Client Explorer shows."""
    clients = tables["dim_client"].copy()
    clients["client"] = clients["first_name"] + " " + clients["last_name"]
    clients["risk_profile"] = clients["risk_profile"].fillna("Unknown")
    bench = tables["dim_benchmark"].rename(columns={"name": "benchmark"})
    snap = tables["fact_portfolio_snapshot"].rename(columns={"snapshot_date": "month"})
    out = (snap
           .merge(clients[["client_id", "client", "client_tier", "risk_profile"]],
                  on="client_id", how="left", validate="many_to_one")
           .merge(_advisors(tables), on="advisor_id", how="left", validate="many_to_one")
           .merge(bench[["benchmark_id", "benchmark"]], on="benchmark_id", how="left",
                  validate="many_to_one"))
    out["year"] = out["month"].dt.year
    for col in ["client", "client_tier", "risk_profile", "advisor", "region", "benchmark"]:
        out[col] = out[col].astype("category")  # smaller and faster to cache
    return out.sort_values(["client_id", "month"], ignore_index=True)
