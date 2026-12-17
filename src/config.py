"""Project-wide paths and business assumptions."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "orders_raw.csv"
CLEAN = ROOT / "data" / "processed" / "orders_clean.csv"
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"
DOCS = ROOT / "docs"
REPORTS = ROOT / "reports"

COMPANY = "Meridian Retail"          # fictional company (synthetic data)
RETURN_HANDLING_COST = 12.0          # assumed cost to process one returned order (USD)
DEEP_DISCOUNT = 0.20                 # discount level treated as "deep"
DISCOUNT_CAP = 0.15                  # policy cap tested in Insight 1
OVERLAP_HAIRCUT = 0.20               # Insights 1 and 2 overlap (discounting drives some regional gap)

PALETTE = {
    "ink": "#12212B", "teal": "#0E7C6B", "red": "#C2362B",
    "amber": "#B7791F", "grey": "#8A99A4", "light": "#DCE3E8",
}
