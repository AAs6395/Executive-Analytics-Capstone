# Executive Analytics Capstone - *Growing Revenue, Shrinking Margin*

Turn analysis into a **concise executive presentation with limitations, recommendations and expected impact**
for a non-technical decision-maker - without overstating certainty.

> **Data note:** this project uses a **synthetic dataset for a fictional company (Meridian Retail)** so the full method
> can be shown end to end. Replace `data/raw/orders_raw.csv` with your internship dataset and re-run the pipeline
> (see *Use your own data*) before presenting the numbers as real findings.

## Deliverables

| Deliverable | File |
|---|---|
| Dashboard (interactive, single file) | [`docs/index.html`](docs/index.html) - publish with GitHub Pages |
| Executive PDF (7 pages) | [`reports/Executive_Report.pdf`](reports/Executive_Report.pdf) |
| Presentation recording | Record with the script in [`presentation/script_3min.md`](presentation/script_3min.md), then paste the link below |

**Dashboard link:** _add your GitHub Pages URL here_  
**Recording link:** _add your Loom / YouTube (unlisted) link here_

## The story (problem -> action)

Revenue is up ~11%, but profit grew only ~5% because margin fell ~1.8 points. Five insights materially affect a decision:

| # | Insight | Action | Annual impact (low - high) |
|---|---|---|---|
| 1 | 20%+ discounts earn about half the margin of everything else | Cap standard discounts at 15% | $8K - $65K |
| 2 | South keeps ~5 fewer margin points than other regions | Review discount authority, freight, sourcing | $8K - $18K |
| 3 | 360 frequent, high-value customers have gone quiet | Targeted win-back programme | $10K - $31K |
| 4 | Electronics returns erase ~$175K of sales a year | Fix top return reasons; track monthly | $4K - $11K |
| 5 | Nov-Dec = ~26% of annual revenue | Stock/staff to the forecast; hold the discount cap | planning forecast $1.44M - $1.97M (6 months) |

Combined (1-4, after a 20% overlap haircut): **~$27K - $108K per year** (base ~$71K). Every insight lists its assumptions and limitations in the PDF and dashboard.

## Run it

```bash
pip install -r requirements.txt
python run_pipeline.py                      # cleans data, builds tables, charts, PDF, dashboard, script
python -m unittest discover -s tests -v     # runs the automated test suite
```

Open `docs/index.html` in any browser (no server needed).

## Publish as ONE link (what the task asks for)

1. Create a GitHub repository and upload this whole folder (`git init && git add . && git commit -m "capstone" && git push`).
2. Repo **Settings -> Pages -> Deploy from a branch -> `main` / `/docs`**. Your dashboard is live at `https://<username>.github.io/<repo>/`.
3. Paste the dashboard URL and your recording link in the two placeholders above, commit, and submit **the repository URL** - the README links to everything else, so one link is enough.

## Use your own data

Keep (or map) these columns in `data/raw/orders_raw.csv`:
`order_id, order_date, customer_id, region, channel, category, product, unit_price, unit_cost, quantity, discount (0-1), returned (Y/N)`.
Delete `data/processed/` and `outputs/`, run `python run_pipeline.py`, then check the generated insight wording in `src/impact.py` still matches what your data shows (titles/recommendations are templated around the findings).

## How it works

```
src/generate_data.py   synthetic, deliberately messy orders (duplicates, bad labels, missing values)
src/clean.py           cleaning + audit log (outputs/tables/cleaning_log.csv)
src/analysis.py        KPIs, segment tables, RFM, concentration, seasonal forecast with back-tested error band
src/impact.py          five insights, each with low/base/high impact, assumptions, limitations
src/charts.py          PNG charts          src/build_pdf.py        executive PDF
src/build_dashboard.py single-file HTML dashboard         src/build_script.py   3-minute script
```

Key modelling choices (all stated in the deliverables): returned orders are treated as fully refunded; impacts use the last 12 months
as baseline; ranges come from explicit scenarios (e.g. 65/80/90% order retention after a discount cap), not a single point estimate;
the forecast is seasonal-naive with trailing growth and an 80th-percentile back-test error band.

## Limitations

Synthetic data; correlation not causation (pilot before rollout); short history (34 months); programme costs not netted off; overlapping insights handled with a simple haircut.
