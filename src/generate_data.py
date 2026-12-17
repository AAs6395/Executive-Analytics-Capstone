"""Generate a realistic *synthetic* order-level dataset for Meridian Retail.

The data is fictional. It is deliberately messy (duplicates, inconsistent text,
missing values, invalid quantities, mixed date formats) so the cleaning step is real work.
Replace data/raw/orders_raw.csv with your internship dataset to re-run the whole pipeline
(keep the same column names or adjust src/clean.py).
"""
import numpy as np
import pandas as pd

START, END = pd.Timestamp("2024-01-01"), pd.Timestamp("2026-10-31")
REGIONS = {"North": .28, "South": .22, "East": .26, "West": .24}
CHANNELS = {"Online": .55, "Retail Store": .30, "Partner": .15}
CATEGORIES = {
    "Electronics":       dict(price=(120, 900), cost=.72, ret=.11, w=.22, n=6),
    "Home & Kitchen":    dict(price=(30, 250),  cost=.58, ret=.05, w=.30, n=8),
    "Apparel":           dict(price=(20, 150),  cost=.50, ret=.09, w=.30, n=8),
    "Office & Stationery": dict(price=(5, 80),  cost=.55, ret=.03, w=.18, n=6),
}
SEASON = {1: .85, 2: .80, 3: .90, 4: .95, 5: 1.0, 6: .95, 7: .90, 8: .95, 9: 1.0, 10: 1.15, 11: 1.6, 12: 1.9}
DISC = np.array([0, .05, .10, .15, .20, .25, .30])
DISC_P = {  # discount depth drifts upward over time -> the margin-erosion story
    2024: [.40, .18, .17, .12, .07, .04, .02],
    2025: [.34, .16, .16, .13, .11, .06, .04],
    2026: [.28, .14, .15, .13, .15, .09, .06],
}


def generate(seed: int = 7, n_orders: int = 26000) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # ---- order dates: seasonality x 14%/yr growth
    days = pd.date_range(START, END, freq="D")
    t = (days - START).days.values / 365.25
    w = np.array([SEASON[d.month] for d in days]) * (1 + 0.14 * t)
    order_dates = pd.Series(days[rng.choice(len(days), n_orders, p=w / w.sum())])

    # ---- customers (region is a customer attribute; ~18% churn during late 2025-26)
    n_c = 3500
    cust_ids = np.array([f"C{i:05d}" for i in range(n_c)])
    early = rng.random(n_c) < 0.60   # most customers already exist when the data window opens
    signup = pd.Series(np.where(
        early,
        (pd.Timestamp("2022-01-01") + pd.to_timedelta(rng.integers(0, 720, n_c), unit="D")).values,
        (pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 910, n_c), unit="D")).values))
    segment = rng.choice(["Consumer", "Corporate", "Small Business"], n_c, p=[.55, .25, .20])
    region_c = rng.choice(list(REGIONS), n_c, p=list(REGIONS.values()))
    activity = rng.lognormal(0, 1.0, n_c) * np.where(segment == "Corporate", 1.8, 1.0)
    churner = rng.random(n_c) < 0.18
    churn_dt = (pd.Timestamp("2025-09-01") + pd.to_timedelta(rng.integers(0, 330, n_c), unit="D")).to_numpy()
    no_churn_dt = (END + pd.Timedelta(days=1000)).to_datetime64()
    churn = pd.Series(np.where(churner, churn_dt, no_churn_dt))
    min_churn = pd.Series(signup + pd.Timedelta(days=90))
    churn = churn.where(churn >= min_churn, min_churn)

    # each month's orders come only from customers who exist and have not churned yet
    cust = np.empty(n_orders, dtype=int)
    months = order_dates.dt.to_period("M")
    for mth in months.unique():
        idx = np.where(months == mth)[0]
        elig = np.where((signup.values <= mth.end_time.to_datetime64()) &
                        (churn.values > mth.start_time.to_datetime64()))[0]
        cust[idx] = rng.choice(elig, len(idx), p=activity[elig] / activity[elig].sum())
    d = order_dates.copy()

    # ---- products / categories
    cat_names = list(CATEGORIES)
    cat = rng.choice(cat_names, n_orders, p=[CATEGORIES[c]["w"] for c in cat_names])
    price_book, prod_name = {}, {}
    for c in cat_names:
        lo, hi = CATEGORIES[c]["price"]
        prices = np.round(np.sort(rng.uniform(lo, hi, CATEGORIES[c]["n"])), 2)
        price_book[c] = prices
        prod_name[c] = [f"{c.split()[0]} Item {i+1}" for i in range(len(prices))]
    p_idx = np.array([rng.integers(0, CATEGORIES[c]["n"]) for c in cat])
    unit_price = np.array([price_book[c][i] for c, i in zip(cat, p_idx)])
    product = np.array([prod_name[c][i] for c, i in zip(cat, p_idx)])

    region = region_c[cust]
    channel = rng.choice(list(CHANNELS), n_orders, p=list(CHANNELS.values()))
    south, partner = region == "South", channel == "Partner"

    # ---- discounts: deeper in South and via Partners
    years = d.dt.year.values
    base = np.array([DISC_P[y] for y in years])
    m_s, m_p = np.ones(7), np.ones(7)
    m_s[4:] = 1.6
    m_p[3:] = 1.3
    prob = base * np.where(south[:, None], m_s, 1) * np.where(partner[:, None], m_p, 1)
    prob /= prob.sum(1, keepdims=True)
    discount = DISC[(prob.cumsum(1) < rng.random(n_orders)[:, None]).sum(1)]

    qty = rng.choice([1, 2, 3, 4, 5, 6], n_orders, p=[.45, .25, .14, .08, .05, .03])
    qty = np.where(cat == "Electronics", np.minimum(qty, 2), qty)
    cost_ratio = np.array([CATEGORIES[c]["cost"] for c in cat])
    unit_cost = np.round(unit_price * cost_ratio * np.where(south, 1.05, 1.0) * rng.uniform(.97, 1.03, n_orders), 2)

    df = pd.DataFrame({
        "order_date": d, "customer_id": cust_ids[cust], "segment": segment[cust], "region": region,
        "channel": channel, "category": cat, "product": product, "unit_price": unit_price,
        "unit_cost": unit_cost, "quantity": qty, "discount": discount,
    }).sort_values("order_date", kind="stable").reset_index(drop=True)
    df.insert(0, "order_id", [f"ORD-{i+1:06d}" for i in range(len(df))])
    df["order_total"] = np.round(df.unit_price * df.quantity * (1 - df.discount), 2)
    # returns follow category and channel (online returns more)
    rp = df.category.map({c: v["ret"] for c, v in CATEGORIES.items()}) + (df.channel == "Online") * .03
    df["returned"] = np.where(rng.random(len(df)) < rp, "Y", "N")

    # ---- inject realistic mess -------------------------------------------------
    df["order_date"] = df.order_date.dt.strftime("%Y-%m-%d")
    alt = rng.random(len(df)) < .03
    df.loc[alt, "order_date"] = pd.to_datetime(df.loc[alt, "order_date"]).dt.strftime("%d-%b-%Y")
    msg = rng.random(len(df))
    df.loc[msg < .04, "region"] = df.loc[msg < .04, "region"].str.lower()
    df.loc[(msg >= .04) & (msg < .07), "region"] = " " + df.loc[(msg >= .04) & (msg < .07), "region"] + " "
    df.loc[rng.random(len(df)) < .015, "region"] = np.nan
    cu = rng.random(len(df)) < .04
    df.loc[cu, "category"] = df.loc[cu, "category"].str.upper()
    bad = rng.random(len(df))
    df.loc[bad < .003, "quantity"] = 0
    df.loc[(bad >= .003) & (bad < .005), "quantity"] = np.nan
    dupes = df.sample(frac=.008, random_state=seed)
    df = pd.concat([df, dupes]).sort_values("order_id", kind="stable").reset_index(drop=True)
    return df


if __name__ == "__main__":
    from src.config import RAW
    out = generate()
    RAW.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(RAW, index=False)
    print(f"Wrote {len(out):,} raw rows -> {RAW}")
