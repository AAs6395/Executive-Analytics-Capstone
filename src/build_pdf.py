"""Executive PDF (concise, non-technical): problem -> five insights -> impact -> action -> limits."""
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

from src import analysis as A
from src.config import CHARTS, COMPANY, REPORTS, OVERLAP_HAIRCUT
from src.impact import money

INK, TEAL, RED, GREY, LIGHT = (colors.HexColor(x) for x in ("#12212B", "#0E7C6B", "#C2362B", "#5B6B76", "#E9EEF1"))
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=INK, alignment=TA_LEFT, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=INK, spaceBefore=8, spaceAfter=4)
H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=TEAL, spaceBefore=4, spaceAfter=2)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=4)
SMALL = ParagraphStyle("S", parent=BODY, fontSize=8, leading=11, textColor=GREY)
BUL = ParagraphStyle("BU", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=2, fontSize=9, leading=12)
BIG = ParagraphStyle("BIG", parent=BODY, fontName="Helvetica-Bold", fontSize=16, leading=19, textColor=INK, spaceAfter=0)

CHART_FOR = {1: "02_discount_margin.png", 2: "03_region_margin.png", 3: "04_customer_segments.png",
             4: "05_returns.png", 5: "06_forecast.png"}


def img(name, w=16.5 * cm):
    from PIL import Image as PI
    iw, ih = PI.open(CHARTS / name).size
    return Image(str(CHARTS / name), width=w, height=w * ih / iw)


def footer(c, d):
    c.saveState(); c.setFont("Helvetica", 7.5); c.setFillColor(GREY)
    c.drawString(2 * cm, 1.2 * cm, f"{COMPANY} - Executive Analytics Capstone - synthetic demonstration data")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {d.page}")
    c.restoreState()


def range_text(i):
    if i["impact"]:
        v = i["impact"]
        return f"{money(v['low'])} to {money(v['high'])} per year (base case {money(v['base'])})"
    v = i["forecast_range"]
    return f"{money(v['low'])} to {money(v['high'])} net revenue over 6 months (base {money(v['base'])})"


def build(df, insights, total, fc, info, ltm_profit):
    REPORTS.mkdir(exist_ok=True)
    kt = A.kpi_table(df)
    rev, prof, marg = (kt.loc[x, "Last 12 months"] for x in ("Net revenue", "Net profit", "Profit margin"))
    rev_g, prof_g = kt.loc["Net revenue", "Change"], kt.loc["Net profit", "Change"]
    marg_pts = (kt.loc["Profit margin", "Last 12 months"] - kt.loc["Profit margin", "Prior 12 months"]) * 100

    k_all = A.kept(df)
    y_start, y_end = int(k_all.year.min()), int(k_all.year.max())
    m_start = k_all[k_all.year == y_start].profit.sum() / k_all[k_all.year == y_start].revenue.sum()
    m_end = k_all[k_all.year == y_end].profit.sum() / k_all[k_all.year == y_end].revenue.sum()
    doc = SimpleDocTemplate(str(REPORTS / "Executive_Report.pdf"), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=2 * cm, title=f"{COMPANY} Executive Analytics Capstone",
                            author="Aashish Joshi")
    s = []
    # ---- page 1: the answer first
    s += [Paragraph("Growing revenue, shrinking margin:<br/>where to act next", H1),
          Paragraph(f"Executive briefing for {COMPANY} leadership - last 12 months to {df.order_date.max():%B %Y}", SMALL), Spacer(1, 8)]
    kp = Table([[Paragraph(f"{money(rev)}", BIG), Paragraph(f"{money(prof)}", BIG), Paragraph(f"{marg:.1%}", BIG)],
                [Paragraph(f"net revenue ({rev_g:+.0%} vs prior year)", SMALL), Paragraph(f"net profit ({prof_g:+.0%})", SMALL),
                 Paragraph(f"profit margin ({marg_pts:+.1f} pts)", SMALL)]], colWidths=[5.6 * cm] * 3)
    kp.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                            ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, 1), (-1, 1), 8)]))
    s += [kp, Spacer(1, 8), Paragraph("The decision", H2),
          Paragraph(f"Sales are growing {rev_g:.0%}, but profit grew only {prof_g:.0%} because margin fell {abs(marg_pts):.1f} points. "
                    f"Leadership should decide whether to <b>tighten discount rules, fix the South region, win back lapsed high-value customers, "
                    f"reduce Electronics returns, and prepare for peak season</b> - in that order of value. "
                    f"Combined, we estimate <b>{money(total['low'])} to {money(total['high'])} of extra annual profit</b> "
                    f"({total['pct_of_ltm_profit']['low']:.0%}-{total['pct_of_ltm_profit']['high']:.0%} of current profit; base case {money(total['base'])}).", BODY),
          Paragraph("Five insights that change a decision", H2)]
    rows = [[Paragraph("<b>Insight</b>", BODY), Paragraph("<b>Action</b>", BODY), Paragraph("<b>Expected impact</b>", BODY)]]
    for i in insights:
        rows.append([Paragraph(f"<b>{i['id']}.</b> {i['title']}", BUL), Paragraph(i["recommendation"], BUL), Paragraph(range_text(i), BUL)])
    t = Table(rows, colWidths=[5.6 * cm, 6.4 * cm, 4.8 * cm], repeatRows=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#C5D0D6")),
                           ("BACKGROUND", (0, 0), (-1, 0), LIGHT), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    s += [t, Spacer(1, 6),
          Paragraph("How certain are we? The direction of each finding is well supported by the data. The size of the benefit is an estimate: it "
                    "rests on stated assumptions (customer response to price, win-back rates, return reduction) that should be tested in a small pilot "
                    "before full rollout. Impact ranges are the point - not a single number to promise.", SMALL), PageBreak()]

    # ---- problem context chart
    s += [Paragraph("The problem in one picture", H2), img("01_revenue_vs_margin.png"),
          Paragraph(f"Net revenue rose {rev_g:.0%} year on year, yet margin trended down - from {m_start:.1%} in {y_start} to {m_end:.1%} so far in {y_end}. "
                    "The next pages show where the margin is going and what to do about it.", BODY)]

    # ---- insights
    for i in insights:
        blk = [Paragraph(f"Insight {i['id']}: {i['title']}", H2), Paragraph(i["finding"], BODY),
               img(CHART_FOR[i["id"]]),
               Paragraph("Recommended action", H3), Paragraph(i["recommendation"], BODY),
               Paragraph("Expected impact", H3), Paragraph(f"<b>{range_text(i)}</b>", BODY),
               Paragraph("Assumptions", H3)] + [Paragraph(a, BUL, bulletText="-") for a in i["assumptions"]] + \
              [Paragraph("Limitations", H3)] + [Paragraph(a, BUL, bulletText="-") for a in i["limitations"]]
        s += [KeepTogether(blk), Spacer(1, 6)]

    # ---- combined impact + roadmap
    s += [Paragraph("Combined impact", H2), img("07_impact_ranges.png"),
          Paragraph(f"Insights 1-4 are added together after a {OVERLAP_HAIRCUT:.0%} haircut on Insights 1+2, because discounting explains part of the regional gap. "
                    "Insight 5 is a planning forecast, so it is not counted as profit.", SMALL),
          ]
    road = [["When", "Action", "Owner (suggested)", "Success measure"],
            ["Next 30 days", "Cap standard discounts at 15%; approval above that", "Commercial / Pricing", "Deep-discount share of orders below 20%"],
            ["Next 30 days", "Lock peak-season stock and staffing to the base forecast", "Operations", "No stock-outs in top products, Nov-Dec"],
            ["30-60 days", "Pilot the cap in one region (A/B) to measure real price response", "Analytics", "Order volume retention versus control"],
            ["30-90 days", "Win-back programme for at-risk high-value customers", "CRM / Marketing", "Reactivation rate; profit per contacted customer"],
            ["60-90 days", "South margin review: discount authority, freight, sourcing", "Regional GM / Finance", "South margin gap closes by 1-2 pts"],
            ["60-90 days", "Electronics return-reason audit and product-page fixes", "Product / Support", "Return rate down 1-2 pts"]]
    rt = Table([[Paragraph(c, BUL) for c in r] for r in road], colWidths=[2.3 * cm, 6.2 * cm, 3.6 * cm, 4.7 * cm], repeatRows=1)
    rt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                            ("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#C5D0D6"))]))
    s += [KeepTogether([Paragraph("Recommended roadmap", H2), rt]), Paragraph("What would change this recommendation", H2)]
    for x in ["A pilot showing customers walk away at a 15% cap in large numbers (retention below about 65%) would shrink Insight 1 - re-run the model with the measured figure.",
              "Evidence that South's higher cost is structural (e.g. freight contracts) would shift the action from discounting to cost negotiation.",
              "A real return-reason breakdown could redirect Insight 4 toward a specific product or supplier."]:
        s.append(Paragraph(x, BUL, bulletText="-"))

    # ---- limitations + method
    s += [Paragraph("Limitations of this analysis", H2)]
    for x in ["<b>Synthetic data.</b> This demonstration uses a generated dataset for a fictional company so the methods can be shown end to end. "
              "Re-running the pipeline on real company data will change every number.",
              "<b>Correlation, not proof.</b> Findings describe patterns; only a controlled pilot proves a price or programme change causes the result.",
              f"<b>Short history.</b> 34 months of data; forecast back-tests cover {info['backtest_points']} points and ignore promotions or external shocks.",
              "<b>Costs.</b> Product cost is taken as given; programme costs (win-back, audits) are not netted off the impact estimates.",
              "<b>Overlap.</b> Insights interact; the combined total is deliberately conservative."]:
        s.append(Paragraph(x, BUL, bulletText="-"))
    s += [Paragraph("Method in brief", H2),
          Paragraph("Orders were cleaned (duplicates, invalid quantities, inconsistent labels, missing regions recovered from customer history), "
                    "revenue and profit were recomputed from price, quantity, discount and cost, and returned orders were treated as fully refunded. "
                    "All figures use the last 12 months unless stated. Full code, tables and an interactive dashboard are in the project repository.", BODY)]
    doc.build(s, onFirstPage=footer, onLaterPages=footer)
