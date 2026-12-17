"""Five decision-grade insights, each with a quantified impact RANGE, assumptions and limitations.

Baseline for every number = last 12 months (LTM) of the data. Impacts are *annual profit* effects in USD,
reported as low / base / high so the audience sees the uncertainty rather than a single point estimate.
"""
import numpy as np
import pandas as pd

from src import analysis as A
from src.config import DEEP_DISCOUNT, DISCOUNT_CAP, OVERLAP_HAIRCUT, RETURN_HANDLING_COST


def money(v):
    a = abs(v)
    s = f"${a/1e6:.2f}M" if a >= 1e6 else f"${a/1e3:.0f}K" if a >= 1e3 else f"${a:.0f}"
    return ("-" if v < 0 else "") + s


def _range(low, base, high):
    lo, hi = min(low, base, high), max(low, base, high)
    return {"low": float(lo), "base": float(min(max(base, lo), hi)), "high": float(hi)}


def build_insights(df):
    ltm, prior = A.split_periods(df)
    k = A.kept(ltm)
    ltm_profit = k.profit.sum()
    out = []

    # ---------------------------------------------------------------- 1. discounting
    deep_all = ltm[ltm.discount >= DEEP_DISCOUNT]
    deep = A.kept(deep_all)
    other = k[k.discount < DEEP_DISCOUNT]
    m_deep, m_other = deep.profit.sum() / deep.revenue.sum(), other.profit.sum() / other.revenue.sum()
    old_profit = deep.profit.sum()
    list_val = deep.unit_price * deep.quantity
    new_profit_per_order = list_val * (1 - DISCOUNT_CAP) - deep.cost

    def delta(retention):
        return float(retention * new_profit_per_order.sum() - old_profit)

    imp1 = _range(delta(.65), delta(.80), delta(.90))
    share_now = (ltm.discount >= DEEP_DISCOUNT).mean()
    share_then = (prior.discount >= DEEP_DISCOUNT).mean()
    out.append({
        "id": 1, "short": "Deep discounts", "kind": "profit",
        "title": "Discounts of 20%+ earn about half the margin of everything else",
        "finding": (f"{share_now:.0%} of orders now carry a 20%+ discount (up from {share_then:.0%} a year earlier). "
                    f"Those orders earn a {m_deep:.0%} margin versus {m_other:.0%} for everything else, "
                    f"and {money(deep.revenue.sum())} of net revenue ({deep.revenue.sum()/k.revenue.sum():.0%}) depends on them."),
        "recommendation": "Cap standard discounts at 15%; require manager approval above that and route clearance to a dedicated programme.",
        "impact": imp1,
        "assumptions": [f"All 20%+ orders are repriced to a {DISCOUNT_CAP:.0%} discount.",
                        "Low / base / high = 65% / 80% / 90% of those orders still happen at the higher price.",
                        "Unit costs unchanged; competitor prices unchanged."],
        "limitations": ["Price elasticity is assumed, not measured - an A/B test in one region should confirm retention.",
                        "Discount depth may be a response to stock levels or competitors that this data cannot show."],
        "evidence": {"margin_deep": float(m_deep), "margin_other": float(m_other),
                     "deep_share_now": float(share_now), "deep_share_prior": float(share_then),
                     "deep_revenue": float(deep.revenue.sum())},
    })

    # ---------------------------------------------------------------- 2. regional gap
    reg = A.by_region(ltm)
    reg = reg[reg.region != "Unknown"].set_index("region")
    worst = reg.margin.idxmin()
    rest = reg.drop(worst)
    m_rest = rest.net_profit.sum() / rest.net_revenue.sum()
    gap = m_rest - reg.loc[worst, "margin"]
    rev_w = reg.loc[worst, "net_revenue"]
    kw = k[k.region == worst]
    kr = k[(k.region != worst) & (k.region != "Unknown")]
    cogs_w = kw.cost.sum() / (kw.unit_price * kw.quantity).sum()
    cogs_r = kr.cost.sum() / (kr.unit_price * kr.quantity).sum()
    imp2 = _range(.25 * gap * rev_w, .40 * gap * rev_w, .60 * gap * rev_w)
    out.append({
        "id": 2, "short": "Regional gap", "kind": "profit",
        "title": f"{worst} keeps {gap*100:.1f} fewer points of margin than the other regions",
        "finding": (f"{worst} margin is {reg.loc[worst,'margin']:.1%} versus {m_rest:.1%} in the other regions. "
                    f"{reg.loc[worst,'deep_share']:.0%} of its orders are 20%+ discounts (others: {rest.deep_share.mean():.0%}) "
                    f"and its cost of goods is {cogs_w:.1%} of list-price value versus {cogs_r:.1%} elsewhere - so both discounting and unit cost contribute."),
        "recommendation": f"Review {worst} discount authority and renegotiate or re-route fulfilment; set a regional margin floor in monthly reviews.",
        "impact": imp2,
        "assumptions": [f"{worst} closes 25% / 40% / 60% of its margin gap to the other regions.",
                        "Revenue in the region is held at last-12-month level."],
        "limitations": ["Discounting (Insight 1) and cost drivers overlap - totals are haircut by "
                        f"{OVERLAP_HAIRCUT:.0%} to avoid double counting.",
                        "Cost differences could reflect product mix or freight terms not captured in the dataset."],
        "evidence": {"region": worst, "margin": float(reg.loc[worst, 'margin']), "margin_rest": float(m_rest),
                     "gap_pts": float(gap * 100), "deep_share": float(reg.loc[worst, 'deep_share'])},
    })

    # ---------------------------------------------------------------- 3. at-risk customers
    r = A.rfm(df)
    ar = r[r.segment == "At risk (high value)"]
    stake = float(ar.annual_profit.sum())
    top_share, n_active = A.concentration(df)
    imp3 = _range(.05 * stake, .10 * stake, .15 * stake)
    out.append({
        "id": 3, "short": "At-risk customers", "kind": "profit",
        "title": f"{len(ar)} frequent, high-value customers have gone quiet",
        "finding": (f"These customers historically generated about {money(stake)} of profit per year but have not ordered recently. "
                    f"Revenue is concentrated: the top 20% of active customers produce {top_share:.0%} of net revenue, "
                    f"so losing high-value buyers hurts disproportionately."),
        "recommendation": "Launch a targeted win-back programme (personal outreach for the top 100, a time-boxed offer for the rest) - not a blanket discount.",
        "impact": imp3,
        "assumptions": ["'At risk' = RFM recency score 1-2 with frequency and spend scores of 3+.",
                        "Win-back succeeds for 5% / 10% / 15% of these customers, restoring their historic annual profit.",
                        "Programme cost is excluded; it should be netted off before approval."],
        "limitations": ["Some customers may have lapsed for reasons outside the company's control (e.g. one-off purchases).",
                        "RFM bands use quintiles and tie-breaking, so borderline customers can move segments."],
        "evidence": {"n_at_risk": int(len(ar)), "annual_profit_at_stake": stake, "top20_share": top_share},
    })

    # ---------------------------------------------------------------- 4. returns
    cat = A.by_category(ltm).set_index("category")
    worst_c = cat.return_rate.idxmax()
    c = cat.loc[worst_c]
    per_pt = c.returned_revenue * c.margin + c.returned_orders * RETURN_HANDLING_COST
    on = ltm[ltm.channel == "Online"]; off = ltm[ltm.channel != "Online"]
    rr_on = on.loc[on.returned, "revenue"].sum() / on.revenue.sum()
    rr_off = off.loc[off.returned, "revenue"].sum() / off.revenue.sum()
    imp4 = _range(.10 * per_pt, .20 * per_pt, .30 * per_pt)
    total_ret = cat.returned_revenue.sum()
    out.append({
        "id": 4, "short": "Returns", "kind": "profit",
        "title": f"{worst_c} returns erase {money(c.returned_revenue)} of sales a year",
        "finding": (f"{worst_c} has the highest return rate ({c.return_rate:.1%} of revenue) and {c.returned_revenue/total_ret:.0%} of all refunded revenue. "
                    f"Online orders return {rr_on:.1%} of revenue versus {rr_off:.1%} in stores and partner channels."),
        "recommendation": f"Fix the top return reasons in {worst_c} (product information, sizing/compatibility checks, packaging) and track return rate as a monthly KPI.",
        "impact": imp4,
        "assumptions": ["Return volume in the category falls 10% / 20% / 30%.",
                        "Each avoided return becomes a kept sale at the category's margin, plus "
                        f"${RETURN_HANDLING_COST:.0f} handling cost saved per order (assumed)."],
        "limitations": ["The dataset has no return reason codes, so the fix itself is a hypothesis to validate.",
                        "Returned goods are assumed to be fully restocked at cost."],
        "evidence": {"category": worst_c, "return_rate": float(c.return_rate), "returned_revenue": float(c.returned_revenue)},
    })

    # ---------------------------------------------------------------- 5. seasonality & forecast
    mon = A.monthly(df)
    fc, info = A.forecast(mon)
    ltm_rev = k.revenue.sum()
    nd_share = k[k.month.dt.month.isin([11, 12])].revenue.sum() / ltm_rev
    nd_fc = fc[fc.month.dt.month.isin([11, 12])]
    out.append({
        "id": 5, "short": "Peak season", "kind": "planning",
        "title": f"November-December delivers {nd_share:.0%} of a year's revenue - plan for it now",
        "finding": (f"The next six months are forecast at {money(fc.base.sum())} net revenue "
                    f"(range {money(fc.low.sum())}-{money(fc.high.sum())}). Nov-Dec 2026 alone is expected to bring "
                    f"{money(nd_fc.base.sum())} ({money(nd_fc.low.sum())}-{money(nd_fc.high.sum())})."),
        "recommendation": "Stock and staff to the base case with contingency toward the high case; hold the 15% discount cap through peak so volume is not bought at a loss.",
        "impact": None,
        "forecast_range": {"low": float(fc.low.sum()), "base": float(fc.base.sum()), "high": float(fc.high.sum())},
        "assumptions": [f"Each month = same month last year x (1 + {info['growth']:.1%}) trailing growth.",
                        f"Range = the 80th-percentile error from {info['backtest_points']} back-tests (+/-{info['band']:.0%})."],
        "limitations": ["Only 34 months of history: two Novembers, one full year-on-year comparison.",
                        "A seasonal-naive model ignores promotions, stock-outs and macro shocks.",
                        "Planning figure, not an incremental profit - excluded from the impact total."],
        "evidence": {"nov_dec_share": float(nd_share), "growth": info["growth"], "band": info["band"]},
    })

    # ---------------------------------------------------------------- combined
    pr = [i for i in out if i["impact"]]
    def comb(key):
        s12 = out[0]["impact"][key] + out[1]["impact"][key]
        return (1 - OVERLAP_HAIRCUT) * s12 + out[2]["impact"][key] + out[3]["impact"][key]
    total = {k_: float(comb(k_)) for k_ in ("low", "base", "high")}
    total["pct_of_ltm_profit"] = {k_: total[k_] / ltm_profit for k_ in ("low", "base", "high")}
    return out, total, fc, info, float(ltm_profit)
