"""Core analytics: KPIs, segment tables, RFM, concentration, and a transparent forecast."""
import numpy as np
import pandas as pd


# ---------- helpers -----------------------------------------------------------
def windows(df):
    last = df.month.max()
    ltm_start = last - pd.DateOffset(months=11)
    prior_start = ltm_start - pd.DateOffset(months=12)
    return ltm_start, prior_start, last


def split_periods(df):
    ltm_start, prior_start, _ = windows(df)
    ltm = df[df.month >= ltm_start]
    prior = df[(df.month >= prior_start) & (df.month < ltm_start)]
    return ltm, prior


def kept(d):
    """Orders that were not returned (returned orders are fully refunded)."""
    return d[~d.returned]


def summarize(d):
    k = kept(d)
    net_rev, profit = k.revenue.sum(), k.profit.sum()
    return {
        "Net revenue": net_rev,
        "Net profit": profit,
        "Profit margin": profit / net_rev,
        "Orders": len(d),
        "Active customers": d.customer_id.nunique(),
        "Avg order value": net_rev / len(k),
        "Return rate (% of revenue)": d.loc[d.returned, "revenue"].sum() / d.revenue.sum(),
        "Deep-discount share of orders": (d.discount >= 0.20).mean(),
    }


def kpi_table(df):
    ltm, prior = split_periods(df)
    a, b = summarize(ltm), summarize(prior)
    return pd.DataFrame({"Last 12 months": a, "Prior 12 months": b}).assign(
        Change=lambda t: t["Last 12 months"] / t["Prior 12 months"] - 1)


# ---------- segment tables ----------------------------------------------------
def _seg(d, by):
    k = kept(d)
    g = k.groupby(by).agg(net_revenue=("revenue", "sum"), net_profit=("profit", "sum"), kept_orders=("order_id", "count"))
    allg = d.groupby(by).agg(orders=("order_id", "count"), gross_revenue=("revenue", "sum"),
                             avg_discount=("discount", "mean"),
                             deep_share=("discount", lambda s: (s >= 0.20).mean()))
    ret = d[d.returned].groupby(by).agg(returned_revenue=("revenue", "sum"), returned_orders=("order_id", "count"))
    out = allg.join(g).join(ret).fillna(0)
    out["margin"] = out.net_profit / out.net_revenue
    out["return_rate"] = out.returned_revenue / out.gross_revenue
    return out.reset_index()


def by_discount(d): return _seg(d, "discount")
def by_region(d): return _seg(d, "region")
def by_category(d): return _seg(d, "category")
def by_channel(d): return _seg(d, "channel")


def monthly(df):
    k = kept(df)
    m = df.groupby("month").agg(orders=("order_id", "count"), gross_revenue=("revenue", "sum"))
    m = m.join(k.groupby("month").agg(net_revenue=("revenue", "sum"), net_profit=("profit", "sum")))
    m["margin"] = m.net_profit / m.net_revenue
    return m.reset_index()


def quarterly_deep_share(df):
    q = df.assign(q=df.order_date.dt.to_period("Q").astype(str)).groupby("q").discount.apply(lambda s: (s >= .20).mean())
    return q.rename("deep_discount_share").reset_index()


# ---------- customers ---------------------------------------------------------
def rfm(df):
    k = kept(df)
    asof = df.order_date.max() + pd.Timedelta(days=1)
    g = k.groupby("customer_id").agg(last=("order_date", "max"), first=("order_date", "min"),
                                     frequency=("order_id", "nunique"), revenue=("revenue", "sum"),
                                     profit=("profit", "sum"))
    g["recency_days"] = (asof - g["last"]).dt.days
    g["tenure_years"] = np.maximum((g["last"] - g["first"]).dt.days / 365, 1)
    g["R"] = pd.qcut(g.recency_days.rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    g["F"] = pd.qcut(g.frequency.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    g["M"] = pd.qcut(g.revenue.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

    def seg(r):
        if r.R >= 4 and r.F >= 4: return "Champions"
        if r.R <= 2 and r.F >= 3 and r.M >= 3: return "At risk (high value)"
        if r.F >= 4: return "Loyal"
        if r.R >= 4 and r.F <= 2: return "New / recent"
        if r.R <= 2: return "Lapsed / low value"
        return "Potential"

    g["segment"] = g.apply(seg, axis=1)
    g["annual_profit"] = g.profit / g.tenure_years
    return g.reset_index()


def concentration(df):
    """Share of last-12-month net revenue produced by the top 20% of customers."""
    ltm, _ = split_periods(df)
    rev = kept(ltm).groupby("customer_id").revenue.sum().sort_values(ascending=False)
    top = rev.head(int(np.ceil(len(rev) * 0.2))).sum() / rev.sum()
    return float(top), len(rev)


# ---------- forecast (seasonal-naive with growth, honest error band) ----------
def forecast(mon, horizon=6):
    s = mon.set_index("month").net_revenue
    n = len(s)
    errs = []
    for o in range(23, n - 1):
        g = s.iloc[o - 11:o + 1].sum() / s.iloc[o - 23:o - 11].sum() - 1
        for lag in range(1, 7):
            i = o + lag
            if i < n:
                errs.append(abs(s.iloc[i] - s.iloc[i - 12] * (1 + g)) / s.iloc[i])
    band = float(np.percentile(errs, 80))
    g_now = s.iloc[-12:].sum() / s.iloc[-24:-12].sum() - 1
    months = pd.date_range(s.index[-1] + pd.DateOffset(months=1), periods=horizon, freq="MS")
    base = np.array([s.iloc[n + h - 12] * (1 + g_now) for h in range(horizon)])
    fc = pd.DataFrame({"month": months, "base": base, "low": base * (1 - band), "high": base * (1 + band)})
    return fc, {"growth": float(g_now), "band": band, "backtest_points": len(errs),
                "mape": float(np.mean(errs))}
