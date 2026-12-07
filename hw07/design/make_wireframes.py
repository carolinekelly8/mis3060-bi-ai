"""Draw labelled wireframes of both report pages (1920x1080 canvas, same layout as hw07.pbix)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
OUT = Path(__file__).resolve().parent
plt.rcParams.update({"text.parse_math": False, "font.family": "DejaVu Sans"})

def page(fname, title, boxes):
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.set_xlim(0, 1920); ax.set_ylim(1080, 0); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 1920, 1080, fill=False, lw=2))
    for x, y, w, h, head, body, accent in boxes:
        ax.add_patch(Rectangle((x, y), w, h, fill=True, fc="#EAF3FA" if accent else "#F4F4F4", ec="#404040", lw=1.2))
        ax.text(x + 10, y + 12, head, fontsize=10, fontweight="bold", va="top", wrap=True)
        ax.text(x + 10, y + 46, body, fontsize=8, va="top", color="#333333", wrap=True)
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / fname, dpi=110); plt.close(fig)

page("wireframe_page1.png", "Wireframe - Page 1: Growth Drivers (1920 x 1080)", [
    (24, 12, 1180, 86, "Heading (text box)", "Question as the title; drill-through hint", False),
    (1240, 12, 320, 86, "Slicer: dim_date[year]", "Dropdown, single select, saved = 2024\nQ: which year?", False),
    (1576, 12, 320, 86, "Slicer: dim_advisor[region]", "Dropdown, multi, saved = All", False),
    (24, 112, 458, 150, "Card: Ending AUM", "[Ending AUM] + subtitle [Ending AUM Comparison]\n(AUM YoY % vs prior year)\nQ: how big is the book now?", True),
    (498, 112, 458, 150, "Card: Net Flows", "[Net Flows]\nQ: how much new money?", False),
    (972, 112, 458, 150, "Card: Market Change", "[Market Change]\nQ: how much from markets?", False),
    (1446, 112, 450, 150, "Card: Organic Growth Rate", "[Organic Growth Rate]\nQ: growth from flows only", False),
    (24, 270, 1872, 44, "Caveat text box: Market Change = residual (performance + fees + other cash effects)", "", False),
    (24, 322, 620, 734, "Waterfall", "Category: Growth Component[Component]\nY: [Growth Amount] (Net flows, Market change, Total)\nTitle: [Title Growth Drivers]\nQ: markets or new money?", True),
    (660, 322, 620, 360, "Stacked bar: by client tier", "Axis: dim_client[client_tier]\nValues: [Net Flows] (accent), [Market Change] (grey)\nSorted by market change desc\nQ: which tiers drove it? (drill-through source)", False),
    (660, 696, 620, 360, "Stacked bar: by region", "Axis: dim_advisor[region]\nValues: [Net Flows], [Market Change]\nQ: which regions drove it?", False),
    (1296, 322, 600, 734, "Bar: share of growth from new money", "Axis: client_tier; Value: [Flow Share of Growth]\nColor: fx [Flow Share Color] (one accent on max)\nQ: where does new money matter?", True),
])
page("wireframe_page2.png", "Wireframe - Page 2: Segment Detail (drill-through on client_tier, Keep all filters)", [
    (24, 18, 80, 50, "Back", "button", False),
    (120, 12, 1100, 60, "Heading", "Segment Detail", False),
    (120, 72, 1100, 70, "Dynamic subtitle (card)", "[Subtitle Segment]: tier · year · region (SELECTEDVALUE)", False),
    (24, 156, 300, 140, "Card: Ending AUM", "", True),
    (336, 156, 300, 140, "Card: Ending Clients", "", False),
    (648, 156, 300, 140, "Card: Avg AUM per Client", "", False),
    (960, 156, 300, 140, "Card: Fee Yield (bps)", "", False),
    (1272, 156, 300, 140, "Card: AUM-Weighted Alpha", "", False),
    (1584, 156, 312, 140, "Card: Alpha Signal", "", False),
    (24, 312, 880, 744, "Line: segment AUM trend", "Axis: dim_date[month]; Y: [Ending AUM]\nQ: how did the segment's AUM move through the year?", True),
    (920, 312, 976, 744, "Table: top 10 clients", "client_id, Client Name, [Ending AUM] (data bars), [AUM-Weighted Alpha]\nVisual filter: Top N 10 client_id by [Ending AUM]\nQ: who are the biggest relationships?", False),
])
print("wireframes written")
