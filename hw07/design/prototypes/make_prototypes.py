"""Prototype the 2024 flows-vs-market split from data/growth_extract.csv (Claude draft).
Each option maps to a visual available in Power BI Desktop. Run from hw07/:
    python design/prototypes/make_prototypes.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HW = Path(__file__).resolve().parents[2]
OUT = HW / "design" / "prototypes"
df = pd.read_csv(HW / "data" / "growth_extract.csv")
y = df[df["year"] == 2024]          # flows and balances are only added within one year

FLOW, MKT, BASE = "#0072B2", "#BFBFBF", "#7F7F7F"   # one accent (net flows), colour-blind safe
plt.rcParams.update({"text.usetex": False, "text.parse_math": False, "font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})
B = 1e9


def fmt_b(v):
    return f"${v / B:,.2f}B" if abs(v) >= 1e8 else f"${v / 1e6:,.0f}M"


# 1 Waterfall (Power BI: Waterfall chart; Category = step, Y = value)
ly, nf, mc, end = y.ending_aum_ly.sum(), y.net_flows.sum(), y.market_change.sum(), y.ending_aum.sum()
fig, ax = plt.subplots(figsize=(8, 4.5))
steps = [("Ending AUM 2023", 0, ly, BASE), ("Net flows", ly, nf, FLOW),
         ("Market change", ly + nf, mc, MKT), ("Ending AUM 2024", 0, end, BASE)]
for i, (lbl, bottom, h, c) in enumerate(steps):
    ax.bar(i, h / B, bottom=bottom / B, color=c, width=0.6)
    ax.text(i, (bottom + h) / B + 0.15, fmt_b(h), ha="center")
ax.set_xticks(range(4), [s[0] for s in steps])
ax.set_ylabel("AUM ($B)")
ax.set_title("Option 1 - Waterfall: markets added $2.01B of 2024 growth; new money $78M", loc="left")
fig.tight_layout(); fig.savefig(OUT / "option1_waterfall.png", dpi=150); plt.close(fig)


# 2 Stacked bar by tier and by region (Power BI: Stacked bar chart; legend = component)
def stacked(ax, dim, title):
    g = y.groupby(dim)[["net_flows", "market_change"]].sum()
    g = g.loc[(g.net_flows + g.market_change).sort_values().index]   # largest growth on top
    ax.barh(g.index, g.net_flows / 1e6, color=FLOW, label="Net flows")
    ax.barh(g.index, g.market_change / 1e6, left=g.net_flows / 1e6, color=MKT, label="Market change")
    for i, (nf_, mc_) in enumerate(zip(g.net_flows, g.market_change)):
        ax.text((nf_ + mc_) / 1e6 + 10, i, f"${(nf_ + mc_) / 1e6:,.0f}M", va="center")
    ax.set_xlabel("2024 AUM change ($M)"); ax.set_title(title, loc="left")


fig, axes = plt.subplots(1, 2, figsize=(11, 4))
stacked(axes[0], "client_tier", "By tier")
stacked(axes[1], "region", "By region")
axes[0].legend(frameon=False, loc="lower right")
fig.suptitle("Option 2 - Stacked bars: UHNW and the Northeast/Mid-Atlantic drove growth, almost all market",
             x=0.01, ha="left")
fig.tight_layout(); fig.savefig(OUT / "option2_stacked_bar.png", dpi=150); plt.close(fig)


# 3 100% stacked bar (Power BI: 100% stacked bar chart) - share of each segment's growth from new money
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
for ax, dim, title in ((axes[0], "client_tier", "By tier"), (axes[1], "region", "By region")):
    g = y.groupby(dim)[["net_flows", "market_change"]].sum()
    share = g.net_flows / (g.net_flows + g.market_change)
    order = share.sort_values().index
    ax.barh(order, share[order] * 100, color=FLOW, label="Net flows")
    ax.barh(order, 100 - share[order] * 100, left=share[order] * 100, color=MKT, label="Market change")
    for i, s in enumerate(share[order]):
        ax.text(s * 100 + 1, i, f"{s:.0%}", va="center")
    ax.set_xlim(0, 100); ax.set_xlabel("% of 2024 AUM change"); ax.set_title(title, loc="left")
from matplotlib.patches import Patch
axes[0].legend(handles=[Patch(color=FLOW, label="Net flows"), Patch(color=MKT, label="Market change")],
               frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
fig.suptitle("Option 3 - 100% stacked: Retail is the only tier where new money is a big share of growth",
             x=0.01, ha="left")
fig.tight_layout(); fig.savefig(OUT / "option3_100pct_stacked.png", dpi=150); plt.close(fig)


# 4 Clustered bar, tier x region small multiples (Power BI: Clustered bar chart with small multiples)
# One fixed region order for every panel (sorted by firm-wide growth) so the shared labels stay correct.
REGION_ORDER = (y.groupby("region")[["net_flows", "market_change"]].sum().sum(axis=1).sort_values().index)
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
for ax, tier in zip(axes, ["UHNW", "HNW", "Retail"]):
    g = y[y.client_tier == tier].set_index("region")[["net_flows", "market_change"]].reindex(REGION_ORDER)
    idx = range(len(g))
    ax.barh([i + 0.2 for i in idx], g.market_change / 1e6, height=0.4, color=MKT, label="Market change")
    ax.barh([i - 0.2 for i in idx], g.net_flows / 1e6, height=0.4, color=FLOW, label="Net flows")
    ax.set_yticks(list(idx), g.index); ax.set_title(tier, loc="left"); ax.set_xlabel("$M (scale differs by panel)")
axes[0].legend(frameon=False, loc="lower right")
fig.suptitle("Option 4 - Clustered bars, small multiples by tier: flows only rival markets in Retail",
             x=0.01, ha="left")
fig.tight_layout(); fig.savefig(OUT / "option4_clustered_small_multiples.png", dpi=150); plt.close(fig)
print("Wrote 4 prototypes to", OUT)
