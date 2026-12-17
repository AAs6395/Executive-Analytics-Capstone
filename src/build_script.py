"""Write the 3-minute presentation script from the computed numbers (so it never goes stale)."""
from src import analysis as A
from src.config import COMPANY
from src.impact import money
from src.config import ROOT


def build(df, insights, total, fc, info):
    kt = A.kpi_table(df)
    rg, pg = kt.loc["Net revenue", "Change"], kt.loc["Net profit", "Change"]
    pts = abs(kt.loc["Profit margin", "Last 12 months"] - kt.loc["Profit margin", "Prior 12 months"]) * 100
    i1, i2, i3, i4, i5 = insights
    t = f"""# 3-minute presentation script (record this)

**Audience:** a non-technical decision-maker. **Goal:** say what to do, what it is worth, and how sure you are.
**Tip:** record your screen on the dashboard (Loom / OBS / Zoom, 1080p). Speak slowly - the spoken lines below run about 3 minutes.
Numbers below match the current run of the pipeline.

---

**0:00 - Problem (20 sec)** *(dashboard headline on screen)*
"{COMPANY} is growing: revenue is up {rg:.0%}. But profit is up only {pg:.0%}, because margin fell {pts:.1f} points.
In the next three minutes I'll show where the margin went and five things leadership can decide on."

**0:20 - Insight 1: discounts (35 sec)** *(scroll to discount chart; set Region = All)*
"{i1['finding']} My recommendation: cap standard discounts at 15%.
That is worth roughly {money(i1['impact']['low'])} to {money(i1['impact']['high'])} a year, depending on how many customers stay at the higher price - and that response is an assumption we should test."

**0:55 - Insight 2: region (25 sec)** *(set Region = South)*
"{i2['title']}. More deep discounts and higher costs both contribute. Fixing part of that gap is worth {money(i2['impact']['low'])} to {money(i2['impact']['high'])}."

**1:20 - Insight 3: customers (25 sec)**
"{i3['title']}. They used to bring about {money(i3['evidence']['annual_profit_at_stake'])} of profit a year. A targeted win-back - not a blanket discount - could recover {money(i3['impact']['low'])} to {money(i3['impact']['high'])}."

**1:45 - Insight 4: returns (20 sec)** *(set Category = Electronics)*
"{i4['title']}. Better product information and checks could save {money(i4['impact']['low'])} to {money(i4['impact']['high'])}."

**2:05 - Insight 5: peak season (20 sec)** *(forecast chart)*
"Next, planning. November and December bring about {i5['evidence']['nov_dec_share']:.0%} of the year's revenue. We forecast {money(i5['forecast_range']['low'])} to {money(i5['forecast_range']['high'])} over six months - stock and staff for the base case with a buffer."

**2:25 - Combined impact and certainty (25 sec)** *(scroll to Combined impact)*
"Together the first four actions could add {money(total['low'])} to {money(total['high'])} of profit a year - about {total['pct_of_ltm_profit']['base']:.0%} of current profit in the base case.
I want to be clear about certainty: the direction of each finding is well supported by the data; the size of the benefit depends on assumptions - mainly how customers react to prices and how many win-backs succeed."

**2:50 - Ask (10 sec)**
"My recommendation: approve the 15% discount cap as a one-region pilot this month, start the win-back programme, and review results in 60 days before scaling."

---
### If asked
- *Is this real data?* No - it is a synthetic dataset for a fictional company, used to demonstrate the method. (Replace it with real data and the pipeline recomputes everything.)
- *Why ranges?* Because the inputs are assumptions; a single number would overstate certainty.
- *What would change your mind?* A pilot showing heavy order loss at a 15% cap.
"""
    (ROOT / "presentation").mkdir(exist_ok=True)
    (ROOT / "presentation" / "script_3min.md").write_text(t, encoding="utf-8")
