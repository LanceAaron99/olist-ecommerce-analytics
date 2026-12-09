"""
Step 4 - Charts for the README and the slide-style summary.
Reads the SQL outputs in reports/sql_outputs and writes PNGs to reports/figures.

Run:  python src/charts.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQLO, FIG = ROOT / "reports" / "sql_outputs", ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#b8b8b8"
INK, INK2 = "#191919", "#666666"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#d0d0d0",
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "axes.titlesize": 13, "axes.titlecolor": INK, "axes.titlelocation": "left",
    "figure.dpi": 150, "axes.axisbelow": True, "savefig.bbox": "tight", "axes.grid": True, "grid.color": "#eeeeee",
})


def load(name):
    return pd.read_csv(SQLO / f"{name}.csv")


def subtitle(ax, text):
    ax.text(0, 1.02, text, transform=ax.transAxes, color=INK2, fontsize=10, va="bottom")


def save(fig, name):
    fig.savefig(FIG / name, facecolor="white")
    plt.close(fig)
    print("saved", name)


# 1. Bad reviews by delivery timing ------------------------------------------
d = load("review_by_delivery_timing")
d["label"] = d.delivery_timing.str[3:].str.replace(" days ", " days\n", regex=False)
colors = [GRAY if "late" not in l else ORANGE for l in d.label]
fig, ax = plt.subplots(figsize=(9, 4.6))
bars = ax.bar(d.label, d.pct_1_2_star, color=colors, width=0.62)
for b, v in zip(bars, d.pct_1_2_star):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%", ha="center", color=INK, fontsize=10)
ax.set_ylim(0, 92); ax.set_ylabel("% of orders rated 1-2 stars"); ax.grid(axis="x", visible=False)
ax.set_title("Once an order is late, bad reviews jump from ~10% to up to 80%", pad=22)
subtitle(ax, "Share of 1-2 star reviews by delivery timing vs the promised date (96,203 delivered orders)")
save(fig, "01_bad_reviews_by_delivery_timing.png")

# 2. Growth vs late rate (small multiples, shared x - never a dual axis) -------
m = load("monthly_kpis"); late = load("late_rate_by_month")
m["order_month"] = pd.to_datetime(m.order_month); late["order_month"] = pd.to_datetime(late.order_month)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, gridspec_kw={"hspace": 0.35})
a1.bar(m.order_month, m.orders, width=22, color=BLUE)
a1.set_title("Orders more than doubled...", pad=8); a1.set_ylabel("Orders per month")
a1.grid(axis="x", visible=False)
a2.plot(late.order_month, late.late_pct, color=ORANGE, lw=2, marker="o", ms=4)
a2.set_title("...and the late-delivery rate spiked at every peak", pad=8); a2.set_ylabel("% delivered late")
for dt, txt in [("2017-11-01", "Black Friday\n2017"), ("2018-03-01", "Feb-Mar 2018\npeak")]:
    v = late.loc[late.order_month == dt, "late_pct"].iat[0]
    a2.annotate(f"{txt}: {v:.0f}%", (pd.Timestamp(dt), v), xytext=(-118, 2), textcoords="offset points",
                color=INK, fontsize=9, va="top")
a2.set_ylim(0, 24)
import matplotlib.dates as mdates
a2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
a2.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
save(fig, "02_growth_vs_late_rate.png")

# 3. Late orders by state -----------------------------------------------------
s = load("late_rate_by_state").head(10).iloc[::-1]
fig, ax = plt.subplots(figsize=(9, 4.8))
c = [ORANGE if st in ("RJ",) else BLUE for st in s.customer_state]
ax.barh(s.customer_state, s.late_orders, color=c, height=0.6)
for y, (n, r) in enumerate(zip(s.late_orders, s.late_pct)):
    ax.text(n + 25, y, f"{int(n):,} late  ({r:.1f}% of orders)", va="center", color=INK, fontsize=9.5)
ax.set_xlim(0, s.late_orders.max() * 1.45); ax.set_xlabel("Late orders (Jan 2017 - Aug 2018)")
ax.grid(axis="y", visible=False)
ax.set_title("Rio de Janeiro: 2nd-most late orders, at almost 3x the Sao Paulo rate", pad=22)
subtitle(ax, "SP and RJ hold 51% of all late orders; RJ is late 12.1% of the time vs 4.5% for SP")
save(fig, "03_late_orders_by_state.png")

# 4. Seller handover ----------------------------------------------------------
h = load("handover_effect_on_lateness").sort_values("late_pct")
fig, ax = plt.subplots(figsize=(7.5, 3.6))
ax.barh(h.seller_handover, h.late_pct, color=[BLUE, ORANGE], height=0.5)
for y, (v, n) in enumerate(zip(h.late_pct, h.orders)):
    ax.text(v + 0.4, y, f"{v:.1f}% late   (n = {int(n):,})", va="center", color=INK, fontsize=10)
ax.set_xlim(0, 30); ax.set_xlabel("% of orders delivered late"); ax.grid(axis="y", visible=False)
ax.set_title("Sellers who miss the handover deadline make lateness 4x likelier", pad=22)
subtitle(ax, "But 72% of late orders were handed over on time: most delay happens in transit")
save(fig, "04_seller_handover_effect.png")

# 5. Seller concentration -----------------------------------------------------
p = load("seller_pareto")
p["tier"] = ["Top 1%", "Top 1-10%", "Top 10-20%", "Top 20-50%", "Bottom 50%"]
fig, ax = plt.subplots(figsize=(9, 4.2))
bars = ax.bar(p.tier, p.pct_of_gmv, color=[ORANGE, ORANGE, BLUE, BLUE, GRAY], width=0.6)
for b, v, n in zip(bars, p.pct_of_gmv, p.sellers):
    ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.0f}%\n({n:,} sellers)", ha="center", color=INK, fontsize=9.5)
ax.set_ylim(0, 55); ax.set_ylabel("% of GMV"); ax.grid(axis="x", visible=False)
ax.set_title("The top 10% of sellers (302) generate 67% of revenue", pad=22)
subtitle(ax, "Share of GMV by seller tier, 2,970 active sellers")
save(fig, "05_seller_concentration.png")

# 6. Top categories -----------------------------------------------------------
cat = load("category_performance").head(10).iloc[::-1]
cat["name"] = cat.category.str.replace("_", " ").str.capitalize()
fig, ax = plt.subplots(figsize=(9, 4.8))
ax.barh(cat.name, cat.gmv_brl / 1e6, color=BLUE, height=0.6)
for y, (g, r, f) in enumerate(zip(cat.gmv_brl, cat.avg_review, cat.freight_pct_of_price)):
    ax.text(g / 1e6 + 0.02, y, f"R${g/1e6:.2f}M   review {r:.2f}   freight {f:.0f}%", va="center", color=INK, fontsize=9)
ax.set_xlim(0, 2.0); ax.set_xlabel("GMV (R$ millions)"); ax.grid(axis="y", visible=False)
ax.set_title("Top 10 categories = 63% of GMV", pad=22)
subtitle(ax, "Bulky home categories (bed/bath, furniture) pay the most freight and score lowest")
save(fig, "06_top_categories.png")
