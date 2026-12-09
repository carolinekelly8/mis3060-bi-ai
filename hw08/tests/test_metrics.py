"""Check the metrics module against the Assignment 6 / 7 verified numbers.

Run from hw08/:  pytest -q
Expected values come from hw06/reports/powerbi_values.csv and hw07/reports/kpi_reconciliation.csv,
except Total Fees and Effective Fee Rate 2024, which are in hw06/powerbi/measures.md, Part C(b).
"""
import ast
import math
from pathlib import Path

import pandas as pd
import pytest

from wildcat import metrics as m
from wildcat.data import build_monthly, client_snapshots, load_tables

CENT = 0.01      # currency tolerance, as in Assignment 6
RATE = 0.0001    # ratio and bps tolerance, as in Assignment 6


@pytest.fixture(scope="session")
def tables():
    return load_tables()


@pytest.fixture(scope="session")
def monthly(tables):
    return build_monthly(tables)


@pytest.fixture(scope="session")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


# ---------- shape ----------
def test_monthly_table_has_4500_rows(monthly):
    assert len(monthly) == 3 * 25 * 60 == 4500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()


def test_client_snapshots_keep_every_snapshot_row(tables):
    snaps = client_snapshots(tables)
    assert len(snaps) == len(tables["fact_portfolio_snapshot"])
    assert not snaps[["client", "client_tier", "advisor", "region", "benchmark"]].isna().any().any()


# ---------- firm level, 2024 ----------
def test_ending_aum_2024(y2024):
    assert m.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)


def test_total_fees_2024(y2024):
    assert m.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)


def test_net_flows_2024(y2024):
    assert m.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)


def test_effective_fee_rate_2024(y2024):
    assert m.effective_fee_rate_bps(y2024) == pytest.approx(45.53, abs=0.005)


def test_fee_yield_and_clients_2024(y2024):
    assert m.fee_yield_bps(y2024) == pytest.approx(43.1543441, abs=RATE)
    assert m.ending_clients(y2024) == 2325


def test_growth_split_2024(monthly):
    split = m.growth_split(monthly, 2024)
    assert split["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert split["aum_yoy_pct"] == pytest.approx(0.1958295798, abs=RATE)
    assert split["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert split["organic_growth_rate"] == pytest.approx(0.0072816591, abs=RATE)


def test_growth_split_adds_up(monthly):
    s = m.growth_split(monthly, 2022)  # a year when AUM fell
    assert s["market_change"] < 0
    assert s["ending_aum_ly"] + s["net_flows"] + s["market_change"] == pytest.approx(s["ending_aum"])


# ---------- segments, 2024 ----------
def test_uhnw_segment_2024(monthly):
    uhnw = monthly[monthly["client_tier"] == "UHNW"]
    split = m.growth_split(uhnw, 2024)
    assert split["ending_aum"] == pytest.approx(9_647_598_426.64, abs=CENT)
    assert split["net_flows"] == pytest.approx(8_101_601.39, abs=CENT)
    y = uhnw[uhnw["year"] == 2024]
    assert m.ending_clients(y) == 244
    assert m.fee_yield_bps(y) == pytest.approx(36.1422128, abs=RATE)
    assert m.weighted_alpha(y) == pytest.approx(0.0140966253, abs=RATE)


def test_northeast_region_2024(monthly):
    split = m.growth_split(monthly[monthly["region"] == "Northeast"], 2024)
    assert split["ending_aum"] == pytest.approx(4_530_738_631.38, abs=CENT)
    assert split["market_change"] == pytest.approx(703_081_496.10, abs=CENT)


def test_segments_sum_to_firm(monthly):
    firm = m.growth_split(monthly, 2024)
    for column in ["client_tier", "region"]:
        parts = m.growth_by(monthly, 2024, column)
        for kpi in ["ending_aum", "net_flows", "market_change"]:
            assert parts[kpi].sum() == pytest.approx(firm[kpi], abs=CENT)


# ---------- traps ----------
def test_trap_ending_aum_is_not_the_sum_of_monthly_aum(y2024):
    naive = y2024["aum"].sum()
    assert naive == pytest.approx(135_459_843_783.73, abs=CENT)  # Assignment 6's "naive SUM"
    assert m.ending_aum(y2024) != pytest.approx(naive)
    assert naive > 10 * m.ending_aum(y2024)


def test_trap_alpha_excludes_suspect_returns(tables, y2024):
    snap = tables["fact_portfolio_snapshot"]
    last = snap[snap["snapshot_date"] == "2024-12-01"]
    with_suspects = (last["aum"] * last["active_alpha_ytd"]).sum() / last["aum"].sum()
    assert m.weighted_alpha(y2024) == pytest.approx(0.0144799468, abs=RATE)
    assert with_suspects > m.weighted_alpha(y2024) + 0.001


def test_trap_firm_fee_rate_is_not_the_average_of_advisor_rates(y2024):
    rates = y2024.groupby("advisor_id")[["fees", "aum_basis"]].sum()
    simple = (rates["fees"] * 120_000 / rates["aum_basis"]).mean()
    assert m.effective_fee_rate_bps(y2024) != pytest.approx(simple, abs=0.1)


def test_first_year_has_no_prior_year(monthly):
    split = m.growth_split(monthly, 2020)
    for kpi in ["ending_aum_ly", "aum_change", "aum_yoy_pct", "market_change", "organic_growth_rate"]:
        assert math.isnan(split[kpi]), f"{kpi} should be NaN in 2020, not zero"
    assert split["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)


# ---------- empty selections and formatting ----------
def test_empty_selection_never_crashes(monthly):
    empty = monthly.iloc[0:0]
    assert math.isnan(m.ending_aum(empty))
    assert math.isnan(m.effective_fee_rate_bps(empty))
    assert math.isnan(m.weighted_alpha(empty))
    assert m.ending_clients(empty) == 0


@pytest.mark.parametrize("value, text", [
    (12_729_572_078.86, "$12.73B"), (77_513_055.26, "$77.5M"), (4_200, "$4.2K"), (12, "$12"),
    (-1_200_000, "-$1.2M"), (999_999_999, "$1.00B"), (999_960, "$1.0M"), (999.7, "$1.0K"),
    (0, "$0"), (-0.2, "$0"), (float("nan"), "n/a"), (None, "n/a")])
def test_money(value, text):
    assert m.money(value) == text


@pytest.mark.parametrize("alpha, text", [
    (0.02, "Outperforming"), (-0.02, "Lagging"), (0.0145, "In line"), (float("nan"), "n/a")])
def test_alpha_signal(alpha, text):
    assert m.alpha_signal(alpha) == text


def test_metrics_module_has_no_streamlit():
    tree = ast.parse(Path(m.__file__).read_text(encoding="utf-8"))
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(n and n.startswith("streamlit") for n in names)
