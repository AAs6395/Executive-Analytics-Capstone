"""Static charts (PNG) used in the executive PDF and the README."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

from src import analysis as A
from src.config import CHARTS, PALETTE as C

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": C["grey"], "axes.labelcolor": C["ink"],
    "xtick.color": C["ink"], "ytick.color": C["ink"], "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 10, "axes.titlelocation": "left",
})
SIZE = (7.4, 2.7)


def _save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(CHARTS / name, dpi=200)
    plt.close(fig)


def money_fmt(v, _=None):
    return f"${v/1e6:.1f}M" if abs(v) >= 1e6 else f"${v/1e3:.0f}K"


def revenue_vs_margin(df):
    m = A.monthly(df)
    fig, ax = plt.subplots(figsize=SIZE)
    ax.bar(m.month, m.net_revenue, width=22, color=C["light"], label="Net revenue")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money_fmt))
    ax2 = ax.twinx()
    ax2.plot(m.month, m.margin * 100, color=C["red"], lw=2, label="Profit margin")
    ax2.set_ylim(20, 36); ax2.spines["right"].set_visible(True); ax2.yaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    ax.set_title("Revenue keeps growing while margin slips")
    _save(fig, "01_revenue_vs_margin.png")


def discount_margin(df):
    ltm, _ = A.split_periods(df)
    t = A.by_discount(ltm)
    fig, ax = plt.subplots(figsize=SIZE)
    cols = [C["red"] if d >= .2 else C["teal"] for d in t.discount]
    b = ax.bar([f"{d:.0%}" for d in t.discount], t.margin * 100, color=cols)
    for r, v in zip(b, t.margin * 100):
        ax.text(r.get_x() + r.get_width() / 2, v + .6, f"{v:.0f}%", ha="center", fontsize=8)
    ax.set_xlabel("Discount level"); ax.set_ylabel("Profit margin")
    ax.yaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    ax.set_title(f"Margin falls from {t.margin.iloc[0]:.0%} at full price to {t.margin.iloc[-1]:.0%} at 30% off")
    _save(fig, "02_discount_margin.png")


def region_margin(df):
    ltm, _ = A.split_periods(df)
    t = A.by_region(ltm); t = t[t.region != "Unknown"].sort_values("margin")
    fig, ax = plt.subplots(figsize=SIZE)
    cols = [C["red"] if i == 0 else C["teal"] for i in range(len(t))]
    b = ax.barh(t.region, t.margin * 100, color=cols)
    for r, v in zip(b, t.margin * 100):
        ax.text(v + .3, r.get_y() + r.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8)
    ax.set_xlim(0, 36); ax.xaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    ax.set_title("Profit margin by region (last 12 months)")
    _save(fig, "03_region_margin.png")


def rfm_chart(df):
    r = A.rfm(df)
    t = r.groupby("segment").agg(customers=("customer_id", "count"), profit=("annual_profit", "sum")).sort_values("profit")
    fig, ax = plt.subplots(figsize=SIZE)
    cols = [C["red"] if s.startswith("At risk") else C["teal"] for s in t.index]
    b = ax.barh(t.index, t.profit, color=cols)
    for rr, v, n in zip(b, t.profit, t.customers):
        ax.text(v + 6000, rr.get_y() + rr.get_height() / 2, f"{money_fmt(v)}  ({n} customers)", va="center", fontsize=8)
    ax.set_xlim(0, t.profit.max() * 1.35); ax.xaxis.set_major_formatter(mt.FuncFormatter(money_fmt))
    ax.set_title("Annual profit by customer segment")
    _save(fig, "04_customer_segments.png")


def returns_chart(df):
    ltm, _ = A.split_periods(df)
    t = A.by_category(ltm).sort_values("return_rate")
    fig, ax = plt.subplots(figsize=SIZE)
    cols = [C["red"] if i == len(t) - 1 else C["teal"] for i in range(len(t))]
    b = ax.barh(t.category, t.return_rate * 100, color=cols)
    for r, v in zip(b, t.return_rate * 100):
        ax.text(v + .2, r.get_y() + r.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8)
    ax.set_xlim(0, 15); ax.xaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    ax.set_title("Return rate by category (% of revenue refunded)")
    _save(fig, "05_returns.png")


def forecast_chart(df, fc):
    m = A.monthly(df).tail(18)
    fig, ax = plt.subplots(figsize=SIZE)
    ax.plot(m.month, m.net_revenue, color=C["ink"], lw=2, label="Actual")
    ax.fill_between(fc.month, fc.low, fc.high, color=C["amber"], alpha=.25, label="Forecast range")
    ax.plot(fc.month, fc.base, color=C["amber"], lw=2, ls="--", label="Base forecast")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money_fmt)); ax.legend(frameon=False, loc="upper left")
    ax.set_title("Net revenue: actual and 6-month forecast")
    _save(fig, "06_forecast.png")


def impact_chart(insights, total):
    items = [(f"{i['id']}. {i['short']}", i["impact"]) for i in insights if i["impact"]]
    items.append(("Combined (overlap-adjusted)", {k: total[k] for k in ("low", "base", "high")}))
    fig, ax = plt.subplots(figsize=(7.4, 2.9))
    for y, (lab, v) in enumerate(items[::-1]):
        col = C["ink"] if lab.startswith("Combined") else C["teal"]
        ax.barh(y, v["high"] - v["low"], left=v["low"], color=col, alpha=.85, height=.5)
        ax.plot([v["base"]] * 2, [y - .3, y + .3], color="white", lw=2)
        ax.text(v["high"] + 1500, y, f"{money_fmt(v['low'])} - {money_fmt(v['high'])}  (base {money_fmt(v['base'])})", va="center", fontsize=8)
    ax.set_yticks(range(len(items))); ax.set_yticklabels([l for l, _ in items[::-1]])
    ax.xaxis.set_major_formatter(mt.FuncFormatter(money_fmt)); ax.set_xlim(0, total["high"] * 1.6)
    ax.set_title("Expected annual profit impact (low - high, white tick = base)")
    _save(fig, "07_impact_ranges.png")


def all_charts(df, insights, total, fc):
    revenue_vs_margin(df); discount_margin(df); region_margin(df); rfm_chart(df)
    returns_chart(df); forecast_chart(df, fc); impact_chart(insights, total)
