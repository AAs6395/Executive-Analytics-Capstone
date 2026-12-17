"""Data cleaning with an auditable log of every fix."""
import numpy as np
import pandas as pd


def clean(raw: pd.DataFrame):
    log = []
    df = raw.copy()
    n0 = len(df)

    # 1. exact duplicate orders
    before = len(df)
    df = df.drop_duplicates(subset="order_id", keep="first")
    log.append(("Duplicate orders removed", before - len(df)))

    # 2. dates in mixed formats -> datetime
    df["order_date"] = pd.to_datetime(df["order_date"], format="mixed", errors="coerce")
    bad_dates = int(df.order_date.isna().sum())
    df = df.dropna(subset=["order_date"])
    log.append(("Rows dropped: unparseable date", bad_dates))

    # 3. invalid quantities
    bad_q = int((df.quantity.isna() | (df.quantity <= 0)).sum())
    df = df[df.quantity.notna() & (df.quantity > 0)].copy()
    df["quantity"] = df.quantity.astype(int)
    log.append(("Rows dropped: missing / non-positive quantity", bad_q))

    # 4. text standardisation
    df["region"] = df.region.str.strip().str.title()
    df["category"] = df.category.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    before_cat = df["category"].copy()
    cat_map = {c.lower(): c for c in df.category.unique() if c != c.upper() or len(c) < 4}
    df["category"] = df.category.map(lambda c: cat_map.get(c.lower(), c))
    log.append(("Category labels standardised", int((before_cat != df["category"]).sum())))

    # 5. missing region: recover from the customer's other orders, else 'Unknown'
    miss = int(df.region.isna().sum())
    mode_region = df.dropna(subset=["region"]).groupby("customer_id").region.agg(lambda s: s.mode().iat[0])
    df["region"] = df.region.fillna(df.customer_id.map(mode_region)).fillna("Unknown")
    log.append(("Missing regions found", miss))
    log.append(("  ...still 'Unknown' after recovery", int((df.region == "Unknown").sum())))

    # 6. business fields: recompute from source columns (never trust a pre-computed total)
    df["returned"] = df.returned.str.upper().eq("Y")
    df["revenue"] = (df.unit_price * df.quantity * (1 - df.discount)).round(2)
    df["cost"] = (df.unit_cost * df.quantity).round(2)
    df["profit"] = (df.revenue - df.cost).round(2)
    df["month"] = df.order_date.dt.to_period("M").dt.to_timestamp()
    df["year"] = df.order_date.dt.year

    log.append(("Raw rows", n0))
    log.append(("Clean rows", len(df)))
    return df.sort_values("order_id").reset_index(drop=True), pd.DataFrame(log, columns=["step", "rows"])
