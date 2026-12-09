"""
Step 5 - Build the analyst Excel workbook (formula-driven, not pasted values).

Sheets
  README            how to use the workbook + colour legend
  Monthly_KPIs      monthly volume, GMV, AOV, growth, late rate (formulas) + chart
  State_Delivery    late orders by state with share, cumulative share, RANK
  Seller_Scorecard  633 sellers, status driven by editable thresholds (IF / COUNTIFS / SUMIFS)
  Category          revenue share and rank by category
  Scenario          what-if: bad reviews avoided if the late rate falls

Blue text = input you can change. Black = formula. Green = link to another sheet.

Run:  python src/build_excel.py
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
SQLO = ROOT / "reports" / "sql_outputs"
OUT = ROOT / "excel" / "olist_analyst_workbook.xlsx"

F = "Arial"
H_FILL = PatternFill("solid", fgColor="1F3864")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
f_head = Font(name=F, bold=True, color="FFFFFF")
f_body = Font(name=F)
f_input = Font(name=F, color="0000FF")
f_link = Font(name=F, color="008000")
f_title = Font(name=F, bold=True, size=14)
f_note = Font(name=F, italic=True, color="666666", size=9)
thin = Border(bottom=Side(style="thin", color="D9D9D9"))

PCT, NUM, BRL, DEC = "0.0%", "#,##0", '"R$"#,##0', "0.00"

wb = Workbook()


def header(ws, row, cols):
    for j, c in enumerate(cols, 1):
        cell = ws.cell(row=row, column=j, value=c)
        cell.font, cell.fill = f_head, H_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 32


def widths(ws, w):
    for j, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(j)].width = x


def body_font(ws, min_row):
    for row in ws.iter_rows(min_row=min_row):
        for c in row:
            if c.font == Font() or c.font.name != F:
                c.font = Font(name=F, color=c.font.color, bold=c.font.bold, italic=c.font.italic)


def add_table(ws, name, ref):
    t = Table(displayName=name, ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(t)


# ---------------------------------------------------------------- README
ws = wb.active
ws.title = "README"
lines = [
    ("Olist E-commerce: Delivery Experience Analysis - Analyst Workbook", f_title),
    ("Real data: Brazilian E-Commerce Public Dataset by Olist (Kaggle), Jan 2017 - Aug 2018.", f_body),
    ("Values in data columns come from the SQL layer (reports/sql_outputs). Every metric column is a live formula.", f_body),
    ("", f_body),
    ("Colour legend", Font(name=F, bold=True)),
    ("Blue text on yellow = input / assumption you can change", f_input),
    ("Black text = formula", f_body),
    ("Green text = formula linking to another sheet", f_link),
    ("", f_body),
    ("Sheets", Font(name=F, bold=True)),
    ("Monthly_KPIs - growth, AOV, late rate per month, 3-month rolling late rate, chart", f_body),
    ("State_Delivery - which states hold the late orders (RANK, cumulative share)", f_body),
    ("Seller_Scorecard - change the thresholds in B3:B4 and every seller's status updates", f_body),
    ("Category - revenue share and rank by product category", f_body),
    ("Scenario - how many 1-2 star reviews a lower late rate would avoid", f_body),
]
for i, (t, f) in enumerate(lines, 1):
    ws.cell(row=i, column=1, value=t).font = f
ws["A6"].fill = INPUT_FILL
ws.column_dimensions["A"].width = 110

# ---------------------------------------------------------------- Monthly
m = pd.read_csv(SQLO / "monthly_kpis.csv")
lt = pd.read_csv(SQLO / "late_rate_by_month.csv")
m = m.merge(lt[["order_month", "delivered_orders", "late_orders"]], on="order_month")
ws = wb.create_sheet("Monthly_KPIs")
cols = ["Month", "Orders", "GMV (R$)", "Delivered orders", "Late orders",
        "AOV (R$)", "GMV MoM growth", "Late rate", "Late rate (3-mo rolling)"]
header(ws, 1, cols)
for i, r in enumerate(m.itertuples(), 2):
    ws.cell(i, 1, pd.Timestamp(r.order_month).to_pydatetime()).number_format = "mmm yyyy"
    ws.cell(i, 2, int(r.orders)).number_format = NUM
    ws.cell(i, 3, float(r.gmv_brl)).number_format = BRL
    ws.cell(i, 4, int(r.delivered_orders)).number_format = NUM
    ws.cell(i, 5, int(r.late_orders)).number_format = NUM
    ws.cell(i, 6, f"=IFERROR(C{i}/B{i},0)").number_format = '"R$"#,##0.00'
    ws.cell(i, 7, "" if i == 2 else f"=IFERROR(C{i}/C{i-1}-1,\"\")").number_format = PCT
    ws.cell(i, 8, f"=IFERROR(E{i}/D{i},0)").number_format = PCT
    ws.cell(i, 9, "" if i < 4 else f"=SUM(E{i-2}:E{i})/SUM(D{i-2}:D{i})").number_format = PCT
last = len(m) + 1
tot = last + 1
ws.cell(tot, 1, "Total / overall").font = Font(name=F, bold=True)
for col, fmt in [(2, NUM), (3, BRL), (4, NUM), (5, NUM)]:
    L = get_column_letter(col)
    c = ws.cell(tot, col, f"=SUM({L}2:{L}{last})"); c.number_format = fmt; c.font = Font(name=F, bold=True)
ws.cell(tot, 6, f"=C{tot}/B{tot}").number_format = '"R$"#,##0.00'
ws.cell(tot, 8, f"=E{tot}/D{tot}").number_format = PCT
ws.cell(tot + 2, 1, "Source: sql/03_business_kpis.sql and sql/04_delivery_and_reviews.sql (Olist public data). "
        "GMV = item prices excl. freight, canceled/unavailable orders removed.").font = f_note
widths(ws, [12, 10, 14, 12, 11, 11, 12, 10, 13])
ws.freeze_panes = "B2"
ch = LineChart()
ch.title = "Late-delivery rate by month"
ch.y_axis.title = "Late rate"; ch.y_axis.number_format = "0%"
ch.add_data(Reference(ws, min_col=8, min_row=1, max_row=last), titles_from_data=True)
ch.add_data(Reference(ws, min_col=9, min_row=1, max_row=last), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=last))
ch.x_axis.number_format = "mmm yy"
ch.height, ch.width = 8, 18
ch.roundedCorners = False
ch.legend.position = "b"; ch.legend.overlay = False
ch.title.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False
ws.add_chart(ch, "K2")

# ---------------------------------------------------------------- State
s = pd.read_csv(SQLO / "late_rate_by_state.csv")
ws = wb.create_sheet("State_Delivery")
cols = ["State", "Delivered orders", "Late orders", "Avg delivery days", "Avg review",
        "Late rate", "Share of all late orders", "Cumulative share", "Rank by late orders"]
header(ws, 1, cols)
n = len(s) + 1
for i, r in enumerate(s.itertuples(), 2):
    ws.cell(i, 1, r.customer_state)
    ws.cell(i, 2, int(r.delivered_orders)).number_format = NUM
    ws.cell(i, 3, int(r.late_orders)).number_format = NUM
    ws.cell(i, 4, float(r.avg_delivery_days)).number_format = "0.0"
    ws.cell(i, 5, float(r.avg_review)).number_format = DEC
    ws.cell(i, 6, f"=C{i}/B{i}").number_format = PCT
    ws.cell(i, 7, f"=C{i}/SUM($C$2:$C${n})").number_format = PCT
    ws.cell(i, 8, f"=SUM($C$2:C{i})/SUM($C$2:$C${n})").number_format = PCT
    ws.cell(i, 9, f"=RANK(C{i},$C$2:$C${n},0)")
ws.cell(n + 2, 1, "Sorted by late orders (business impact). Source: sql/04_delivery_and_reviews.sql").font = f_note
widths(ws, [8, 12, 11, 11, 10, 10, 13, 12, 11])
ws.freeze_panes = "B2"

# ---------------------------------------------------------------- Sellers
sc = pd.read_csv(SQLO / "seller_scorecard.csv")
ws = wb.create_sheet("Seller_Scorecard")
ws["A1"] = "Seller scorecard (sellers with 30+ orders)"; ws["A1"].font = f_title
ws["A3"], ws["A4"] = "Late-rate threshold", "Review-score threshold"
ws["B3"], ws["B4"] = 0.12, 3.9
ws["B3"].number_format, ws["B4"].number_format = PCT, DEC
for c in ("B3", "B4"):
    ws[c].font, ws[c].fill = f_input, INPUT_FILL
ws["C3"] = "A seller is 'Action' if late rate >= threshold AND review < threshold; 'Watch' if only one is true."
ws["C3"].font = f_note
ws["B3"].comment = Comment("Assumption: ~2x the marketplace late rate (6.8%). Change to test stricter rules.", "Analyst")

ws["E3"] = "Status"; ws["F3"] = "Sellers"; ws["G3"] = "GMV (R$)"; ws["H3"] = "Share of GMV"
for c in ("E3", "F3", "G3", "H3"):
    ws[c].font, ws[c].fill = f_head, H_FILL
start = 8
end = start + len(sc)
for j, status in enumerate(["Action", "Watch", "Healthy"], 4):
    ws.cell(j, 5, status)
    ws.cell(j, 6, f"=COUNTIFS($I${start + 1}:$I${end},E{j})")
    ws.cell(j, 7, f"=SUMIFS($D${start + 1}:$D${end},$I${start + 1}:$I${end},E{j})").number_format = BRL
    ws.cell(j, 8, f"=G{j}/SUM($G$4:$G$6)").number_format = PCT

cols = ["Seller ID", "State", "Orders", "GMV (R$)", "Handover miss rate", "Late rate",
        "Avg review", "GMV quartile", "Status"]
header(ws, start, cols)
for i, r in enumerate(sc.itertuples(), start + 1):
    ws.cell(i, 1, r.seller_id); ws.cell(i, 2, r.seller_state)
    ws.cell(i, 3, int(r.orders)).number_format = NUM
    ws.cell(i, 4, float(r.gmv_brl)).number_format = BRL
    ws.cell(i, 5, r.handover_miss_pct / 100).number_format = PCT
    ws.cell(i, 6, r.late_pct / 100).number_format = PCT
    ws.cell(i, 7, float(r.avg_review)).number_format = DEC
    ws.cell(i, 8, int(r.gmv_quartile))
    ws.cell(i, 9, f'=IF(AND(F{i}>=$B$3,G{i}<$B$4),"Action",IF(OR(F{i}>=$B$3,G{i}<$B$4),"Watch","Healthy"))')
add_table(ws, "SellerScorecard", f"A{start}:I{end}")
widths(ws, [36, 7, 9, 13, 12, 10, 10, 10, 11])
ws.freeze_panes = f"B{start + 1}"

# ---------------------------------------------------------------- Category
c = pd.read_csv(SQLO / "category_performance.csv")
ws = wb.create_sheet("Category")
cols = ["Category", "Orders", "GMV (R$)", "Avg item price (R$)", "Freight % of price",
        "Avg review", "Late rate", "Share of GMV", "GMV rank"]
header(ws, 1, cols)
n = len(c) + 1
for i, r in enumerate(c.itertuples(), 2):
    ws.cell(i, 1, r.category.replace("_", " "))
    ws.cell(i, 2, int(r.orders)).number_format = NUM
    ws.cell(i, 3, float(r.gmv_brl)).number_format = BRL
    ws.cell(i, 4, float(r.avg_item_price)).number_format = '"R$"#,##0.00'
    ws.cell(i, 5, r.freight_pct_of_price / 100).number_format = PCT
    ws.cell(i, 6, float(r.avg_review) if pd.notna(r.avg_review) else None).number_format = DEC
    ws.cell(i, 7, r.late_pct / 100 if pd.notna(r.late_pct) else None).number_format = PCT
    ws.cell(i, 8, f"=C{i}/SUM($C$2:$C${n})").number_format = PCT
    ws.cell(i, 9, f"=RANK(C{i},$C$2:$C${n},0)")
add_table(ws, "CategoryPerf", f"A1:I{n}")
widths(ws, [34, 9, 13, 12, 11, 10, 9, 10, 9])
ws.freeze_panes = "B2"

# ---------------------------------------------------------------- Scenario
ws = wb.create_sheet("Scenario")
ws["A1"] = "What-if: bad reviews avoided by cutting the late-delivery rate"; ws["A1"].font = f_title
rows = [
    ("Delivered orders, last 12 months", "=SUM(Monthly_KPIs!D10:D21)", NUM, "link",
     "Sep 2017 - Aug 2018, linked to Monthly_KPIs"),
    ("Current late rate (last 12 months)", "=SUM(Monthly_KPIs!E10:E21)/SUM(Monthly_KPIs!D10:D21)", PCT, "link",
     "Linked to Monthly_KPIs"),
    ("Target late rate", 0.05, PCT, "input", "Change me. 2017 Jan-Aug level was 3.5%"),
    ("Bad-review rate when late", 0.629, PCT, "input", "From reports/stats_results.md test 1 (62.9%)"),
    ("Bad-review rate when on time", 0.095, PCT, "input", "From reports/stats_results.md test 1 (9.5%)"),
    ("Late orders avoided per year", "=B3*(B4-B5)", NUM, "calc", ""),
    ("1-2 star reviews avoided per year", "=B8*(B6-B7)", NUM, "calc", "Late orders avoided x extra bad-review risk"),
    ("Bad reviews avoided per 1,000 orders", "=B9/B3*1000", "0.0", "calc", ""),
]
for i, (label, val, fmt, kind, note) in enumerate(rows, 3):
    ws.cell(i, 1, label).font = f_body
    cell = ws.cell(i, 2, val); cell.number_format = fmt
    cell.font = {"input": f_input, "link": f_link}.get(kind, Font(name=F, bold=kind == "calc"))
    if kind == "input":
        cell.fill = INPUT_FILL
    ws.cell(i, 3, note).font = f_note
ws["A13"] = "Sensitivity: reviews avoided at different target late rates"; ws["A13"].font = Font(name=F, bold=True)
header_row = 14
for j, h in enumerate(["Target late rate", "Late orders avoided", "1-2 star reviews avoided"], 1):
    cell = ws.cell(header_row, j, h); cell.font, cell.fill = f_head, H_FILL
for k, t in enumerate([0.07, 0.06, 0.05, 0.04, 0.035, 0.03], header_row + 1):
    ws.cell(k, 1, t).number_format = PCT; ws.cell(k, 1).font, ws.cell(k, 1).fill = f_input, INPUT_FILL
    ws.cell(k, 2, f"=MAX(0,$B$3*($B$4-A{k}))").number_format = NUM
    ws.cell(k, 3, f"=B{k}*($B$6-$B$7)").number_format = NUM
ws.cell(22, 1, "Scenario, not a forecast: assumes the gap between late and on-time bad-review rates stays constant.").font = f_note
widths(ws, [40, 18, 60])

for sh in wb.worksheets:
    sh.sheet_view.showGridLines = sh.title in ("Seller_Scorecard",)
    for row in sh.iter_rows():
        for cell in row:
            if cell.value is not None and cell.font.name != F:
                cell.font = Font(name=F, bold=cell.font.bold, italic=cell.font.italic,
                                 color=cell.font.color, size=cell.font.size)

OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print("saved", OUT)
