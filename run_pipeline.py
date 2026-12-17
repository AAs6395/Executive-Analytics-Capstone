"""One command rebuilds everything: python run_pipeline.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd

from src import analysis as A, build_dashboard, build_pdf, build_script, charts, clean, generate_data
from src.config import CLEAN, RAW, TABLES
from src.impact import build_insights


def main():
    for p in (RAW.parent, CLEAN.parent, TABLES):
        p.mkdir(parents=True, exist_ok=True)
    if not RAW.exists():
        print("No raw data found - generating synthetic dataset ...")
        generate_data.generate().to_csv(RAW, index=False)

    raw = pd.read_csv(RAW)
    df, log = clean.clean(raw)
    df.to_csv(CLEAN, index=False)
    log.to_csv(TABLES / "cleaning_log.csv", index=False)
    print(log.to_string(index=False))

    ltm, _ = A.split_periods(df)
    A.kpi_table(df).to_csv(TABLES / "kpis.csv")
    A.monthly(df).to_csv(TABLES / "monthly.csv", index=False)
    A.by_discount(ltm).to_csv(TABLES / "by_discount_ltm.csv", index=False)
    A.by_region(ltm).to_csv(TABLES / "by_region_ltm.csv", index=False)
    A.by_category(ltm).to_csv(TABLES / "by_category_ltm.csv", index=False)
    A.by_channel(ltm).to_csv(TABLES / "by_channel_ltm.csv", index=False)
    A.quarterly_deep_share(df).to_csv(TABLES / "deep_discount_share_by_quarter.csv", index=False)
    A.rfm(df).to_csv(TABLES / "rfm_customers.csv", index=False)

    insights, total, fc, info, ltm_profit = build_insights(df)
    fc.to_csv(TABLES / "forecast.csv", index=False)
    (TABLES / "insights.json").write_text(json.dumps(
        {"insights": insights, "total": total, "forecast_info": info}, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))

    charts.all_charts(df, insights, total, fc)
    build_pdf.build(df, insights, total, fc, info, ltm_profit)
    build_dashboard.build(df, insights, total, fc, info, ltm_profit)
    build_script.build(df, insights, total, fc, info)
    print("\nDone -> reports/Executive_Report.pdf, docs/index.html, outputs/")


if __name__ == "__main__":
    main()
