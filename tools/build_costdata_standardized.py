"""Standardise CostData.xlsx (firm-level logistics cost survey) into one clean workbook.

Input : data/raw/costdata/CostData.xlsx (as received from the supervisor, 3-Dec-2026; creator "SG LAB", 25-Aug-2026)
Output: results/costdata/CostData_Standardized.xlsx  (formulas; Excel/LibreOffice compute them on opening)
Run   : python tools/build_costdata_standardized.py   (from the repo root)

Sheets
  README                - source, TA clarifications, units, grading rule, column dictionary
  Original_As_Received  - all 42 data rows exactly as received, with block and source row number
  Firms_Standardized    - one row per unique firm (33), units stated in every header, derived columns as formulas
  Calc_Helpers          - helper columns that keep a value only where it qualifies (used by the ranges)
  Parameter_Ranges      - n, min, P25, median, P75, max of every standardised parameter (formulas)
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "raw", "costdata", "CostData.xlsx")
OUT = os.path.join(ROOT, "results", "costdata", "CostData_Standardized.xlsx")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

RAW_HDR = ['Name of Industry / Firm', 'Main Commodity / Product', 'Category of Commodity', 'Road - Total Cost',
           'Rail - Total Cost', 'Others - Total Cost', 'Primary Driver - Cost (Scale 1-10)',
           'Average Packing Cost per Tonne', 'Loading Cost at Origin', 'Unloading Cost at Destination',
           'Handling Cost at Railway Terminal (if applicable)', 'Cost - Factory to Railway Terminal',
           'Cost - Destination Railway Station to Final Destination', 'Warehousing / Storage Cost During Transit',
           'Insurance Cost for Cargo Transportation', 'Other Logistics Costs (if any)',
           'Total Cost of Transportation by Road', 'Estimated Total Cost if Transported by Rail']

# ---------------------------------------------------------------- read the source exactly
ws0 = openpyxl.load_workbook(SRC).worksheets[0]
rows, block = [], None
for i, r in enumerate(ws0.iter_rows(values_only=True), start=1):
    if r[0] and all(v is None for v in r[1:]):
        block = r[0].strip()
        continue
    if r[0] == RAW_HDR[0]:
        assert list(r) == RAW_HDR, f"header changed at row {i}"
        continue
    if r[0] is None:
        assert all(v is None for v in r), f"row {i} has data without a firm name"
        continue
    rows.append({"block": block, "src_row": i, "vals": list(r)})
assert len(rows) == 42, len(rows)

firms = {}
for r in rows:
    name = r["vals"][0].strip()
    if name in firms:
        assert firms[name]["vals"][1:] == r["vals"][1:], f"duplicate {name} differs"
        firms[name]["blocks"].append(r["block"]); firms[name]["src_rows"].append(r["src_row"])
    else:
        firms[name] = {"vals": r["vals"], "blocks": [r["block"]], "src_rows": [r["src_row"]]}
assert len(firms) == 33, len(firms)

# ---------------------------------------------------------------- styles
F = "Arial"
f_norm = Font(name=F, size=10)
f_bold = Font(name=F, size=10, bold=True)
f_title = Font(name=F, size=13, bold=True)
f_input = Font(name=F, size=10, color="0000FF")      # values as received
f_hdr = Font(name=F, size=10, bold=True, color="FFFFFF")
fill_hdr = PatternFill("solid", fgColor="1F3864")
fill_in = PatternFill("solid", fgColor="EAF1FB")
fill_der = PatternFill("solid", fgColor="F2F2F2")
fill_key = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
center = Alignment(horizontal="center", vertical="center", wrap_text=True)

wb = openpyxl.Workbook()

# ---------------------------------------------------------------- Original_As_Received
wo = wb.active
wo.title = "Original_As_Received"
hdr = ["Block (sheet section)", "Source row in CostData.xlsx"] + RAW_HDR
wo.append(hdr)
for r in rows:
    wo.append([r["block"], r["src_row"]] + r["vals"])
for c in range(1, len(hdr) + 1):
    h = wo.cell(1, c); h.font = f_hdr; h.fill = fill_hdr; h.alignment = center; h.border = box
for rr in wo.iter_rows(min_row=2):
    for c in rr:
        c.font = f_input if c.column > 2 else f_norm; c.border = box
wo.freeze_panes = "D2"; wo.row_dimensions[1].height = 60
for c in range(1, len(hdr) + 1):
    wo.column_dimensions[L(c)].width = 28 if c in (3, 4, 5) else 14

# ---------------------------------------------------------------- Firms_Standardized
wf = wb.create_sheet("Firms_Standardized")
# assumption cells (top): last-mile distances given by the TA
wf["A1"] = "Firms_Standardized: one row per unique firm (33). Blue = value as received; black = formula."; wf["A1"].font = f_title
wf["A2"] = "Last-mile road distance (km), low / typical / high:"; wf["A2"].font = f_bold
wf["H2"], wf["I2"], wf["J2"] = 30, 40, 50
for c in ("H2", "I2", "J2"):
    wf[c].font = Font(name=F, size=10, bold=True, color="0000FF"); wf[c].fill = fill_key; wf[c].border = box
wf["K2"] = "Source: research scholar Ranit Senapati (WhatsApp, 12-Dec-2026): 'take the average last mile distance between 30-50 km'; typical = midpoint."
wf["K2"].font = Font(name=F, size=9, italic=True)
wf["A3"] = ("Rate-unit rule: in columns Road/Rail/Others (combined logistics) a value <= 30 is Rs/t/km and a value >= 425 is Rs/t "
            "(no value lies between; TA confirmed 12-Dec-2026). Quality grade rule: see README.")
wf["A3"].font = Font(name=F, size=9, italic=True)

cols = [
    ("firm_id", "Firm ID", None),
    ("firm", "Firm (as received)", None),
    ("product", "Main commodity / product (as received)", None),
    ("category", "Category of commodity (as received)", None),
    ("blocks", "Sheet block(s) where the firm appears", None),
    ("src_rows", "Source row(s) in CostData.xlsx", None),
    ("rate_unit", "Unit of Road/Rail/Others (combined logistics)", None),
    ("road_comb_raw", "Road part, combined rail+road logistics: value as received", "Rs/t/km or Rs/t (see unit)"),
    ("rail_comb_raw", "Rail part, combined logistics: value as received", "Rs/t/km or Rs/t (see unit)"),
    ("oth_comb_raw", "Others part, combined logistics: value as received", "Rs/t/km or Rs/t (see unit)"),
    ("road_rate", "Road part rate (Rs/t/km)", "Rs/t/km"),
    ("rail_rate", "Rail part rate (Rs/t/km)", "Rs/t/km"),
    ("oth_rate", "Others part rate (Rs/t/km)", "Rs/t/km"),
    ("road_rst", "Road part as stated (Rs/t)", "Rs/t"),
    ("rail_rst", "Rail part as stated (Rs/t)", "Rs/t"),
    ("oth_rst", "Others part as stated (Rs/t)", "Rs/t"),
    ("road_at_lo", "Road part at low last-mile km (Rs/t) = rate x km", "Rs/t"),
    ("road_at_typ", "Road part at typical last-mile km (Rs/t)", "Rs/t"),
    ("road_at_hi", "Road part at high last-mile km (Rs/t)", "Rs/t"),
    ("road_only", "Total cost, road only (Rs/t)", "Rs/t"),
    ("rail_est", "Estimated total cost if by rail (Rs/t)", "Rs/t"),
    ("implied_km", "Implied road km = road-only total / road rate (per-km rows only)", "km"),
    ("rail_minus_road", "Rail estimate minus road-only total (Rs/t)", "Rs/t"),
    ("packing", "Packing (Rs/t as stated)", "Rs/t"),
    ("load_orig", "Loading at origin (Rs/t as stated)", "Rs/t"),
    ("unload_dest", "Unloading at destination (Rs/t as stated)", "Rs/t"),
    ("handling", "Handling at railway terminal (Rs/t as stated)", "Rs/t"),
    ("first_mile", "First mile: factory -> railway terminal (Rs/t as stated)", "Rs/t"),
    ("last_mile", "Last mile: destination station -> final destination (Rs/t as stated)", "Rs/t"),
    ("warehousing", "Warehousing / storage in transit (Rs/t as stated)", "Rs/t"),
    ("insurance", "Insurance (Rs/t as stated)", "Rs/t"),
    ("other_log", "Other logistics costs (Rs/t as stated)", "Rs/t"),
    ("comp_sum", "Sum of the 9 cost components (Rs/t)", "Rs/t"),
    ("comp_ratio", "Component sum / larger of road-only and rail totals", "ratio"),
    ("grade", "Quality grade (A/B/C)", None),
    ("driver", "Primary driver - cost (scale 1-10, as received)", "scale"),
    ("notes", "Notes and flags", None),
]
key = [c[0] for c in cols]
col = {k: i + 1 for i, k in enumerate(key)}
CL = {k: L(col[k]) for k in key}
HR = 5  # header row
for k, title, unit in cols:
    c = wf.cell(HR, col[k], title); c.font = f_hdr; c.fill = fill_hdr; c.alignment = center; c.border = box
wf.row_dimensions[HR].height = 75

raw_index = {h: i for i, h in enumerate(RAW_HDR)}
def rv(v, h):
    return v[raw_index[h]]

notes_extra = {
    "LDC Metal": "Rates 22/30 Rs/t/km are far above every other per-km row (1.2-15): possible entry error.",
    "Ultra Tech Cement": "Packing 1,600 Rs/t is far above the typical 37-48 Rs/t.",
    "MAAN STEEL AND POWER LIMITED(MSPL)": "Packing 2,500 Rs/t is far above the typical 37-48 Rs/t.",
    "Lakh Datar Associates India LLP": "Several components blank; totals by road/rail (2,200/1,600) far above its combined road/rail (425/550).",
    "Govind Steel Company Limited": "Main commodity blank in the source.",
    "Max Cement (Green Vally Industries Limited).": "Insurance 270 and warehousing 350 Rs/t far above the typical 6-8 and 30-42 Rs/t.",
}
first = HR + 1
for n, (name, d) in enumerate(firms.items()):
    v = d["vals"]; r = first + n
    unit = "Rs/t/km" if rv(v, 'Road - Total Cost') <= 30 else "Rs/t"
    assert (rv(v, 'Rail - Total Cost') <= 30) == (unit == "Rs/t/km"), name
    put = {
        "firm_id": f"F{n + 1:02d}", "firm": name, "product": rv(v, RAW_HDR[1]), "category": rv(v, RAW_HDR[2]),
        "blocks": ", ".join(d["blocks"]), "src_rows": ", ".join(map(str, d["src_rows"])), "rate_unit": unit,
        "road_comb_raw": rv(v, 'Road - Total Cost'), "rail_comb_raw": rv(v, 'Rail - Total Cost'),
        "oth_comb_raw": rv(v, 'Others - Total Cost'),
        "road_only": rv(v, 'Total Cost of Transportation by Road'),
        "rail_est": rv(v, 'Estimated Total Cost if Transported by Rail'),
        "packing": rv(v, 'Average Packing Cost per Tonne'), "load_orig": rv(v, 'Loading Cost at Origin'),
        "unload_dest": rv(v, 'Unloading Cost at Destination'),
        "handling": rv(v, 'Handling Cost at Railway Terminal (if applicable)'),
        "first_mile": rv(v, 'Cost - Factory to Railway Terminal'),
        "last_mile": rv(v, 'Cost - Destination Railway Station to Final Destination'),
        "warehousing": rv(v, 'Warehousing / Storage Cost During Transit'),
        "insurance": rv(v, 'Insurance Cost for Cargo Transportation'),
        "other_log": rv(v, 'Other Logistics Costs (if any)'),
        "driver": rv(v, 'Primary Driver - Cost (Scale 1-10)'),
    }
    for k, val in put.items():
        c = wf.cell(r, col[k], val); c.font = f_input if k not in ("firm_id", "blocks", "src_rows", "rate_unit") else f_norm
        c.fill = fill_in if k not in ("firm_id", "blocks", "src_rows", "rate_unit") else PatternFill()
    g = lambda k: f"{CL[k]}{r}"
    perkm = f'{g("rate_unit")}="Rs/t/km"'
    f = {
        "road_rate": f'=IF(AND({perkm},ISNUMBER({g("road_comb_raw")})),{g("road_comb_raw")},"")',
        "rail_rate": f'=IF(AND({perkm},ISNUMBER({g("rail_comb_raw")})),{g("rail_comb_raw")},"")',
        "oth_rate": f'=IF(AND({perkm},ISNUMBER({g("oth_comb_raw")})),{g("oth_comb_raw")},"")',
        "road_rst": f'=IF(AND(NOT({perkm}),ISNUMBER({g("road_comb_raw")})),{g("road_comb_raw")},"")',
        "rail_rst": f'=IF(AND(NOT({perkm}),ISNUMBER({g("rail_comb_raw")})),{g("rail_comb_raw")},"")',
        "oth_rst": f'=IF(AND(NOT({perkm}),ISNUMBER({g("oth_comb_raw")})),{g("oth_comb_raw")},"")',
        "road_at_lo": f'=IF(ISNUMBER({g("road_rate")}),{g("road_rate")}*$H$2,"")',
        "road_at_typ": f'=IF(ISNUMBER({g("road_rate")}),{g("road_rate")}*$I$2,"")',
        "road_at_hi": f'=IF(ISNUMBER({g("road_rate")}),{g("road_rate")}*$J$2,"")',
        "implied_km": f'=IF(AND(ISNUMBER({g("road_rate")}),ISNUMBER({g("road_only")})),{g("road_only")}/{g("road_rate")},"")',
        "rail_minus_road": f'=IF(AND(ISNUMBER({g("rail_est")}),ISNUMBER({g("road_only")})),{g("rail_est")}-{g("road_only")},"")',
        "comp_sum": f'=IF(COUNT({g("packing")}:{g("other_log")})=0,"",SUM({g("packing")}:{g("other_log")}))',
        "comp_ratio": f'=IF(AND(ISNUMBER({g("comp_sum")}),MAX({g("road_only")},{g("rail_est")})>0),{g("comp_sum")}/MAX({g("road_only")},{g("rail_est")}),"")',
        "grade": (f'=IF({g("comp_ratio")}="","C",IF({g("comp_ratio")}>1.1,"C",'
                  f'IF(AND(ISNUMBER({g("insurance")}),{g("insurance")}<=20),"A","B")))'),
    }
    for k, fm in f.items():
        c = wf.cell(r, col[k], fm); c.font = f_norm; c.fill = fill_der
    note = []
    if len(d["blocks"]) > 1:
        note.append(f"Listed in {len(d['blocks'])} blocks ({', '.join(d['blocks'])}) with identical values; kept once.")
    if name in notes_extra: note.append(notes_extra[name])
    if rv(v, 'Category of Commodity') is None: note.append("Category blank in the source.")
    wf.cell(r, col["notes"], " ".join(note)).font = f_norm
    for k in key:
        wf.cell(r, col[k]).border = box
        wf.cell(r, col[k]).alignment = Alignment(vertical="top", wrap_text=k in ("firm", "product", "category", "blocks", "notes"))
last = first + len(firms) - 1
for k in ("road_rate", "rail_rate", "oth_rate"):
    for r in range(first, last + 1): wf[f"{CL[k]}{r}"].number_format = "0.0"
for k in ("road_rst", "rail_rst", "oth_rst", "road_at_lo", "road_at_typ", "road_at_hi", "road_only", "rail_est",
          "rail_minus_road", "packing", "load_orig", "unload_dest", "handling", "first_mile", "last_mile",
          "warehousing", "insurance", "other_log", "comp_sum"):
    for r in range(first, last + 1): wf[f"{CL[k]}{r}"].number_format = "#,##0;-#,##0;0"
for r in range(first, last + 1):
    wf[f"{CL['implied_km']}{r}"].number_format = "0"; wf[f"{CL['comp_ratio']}{r}"].number_format = "0.00"
widths = {"firm_id": 7, "firm": 30, "product": 22, "category": 26, "blocks": 18, "src_rows": 10, "rate_unit": 10, "notes": 50}
for k in key: wf.column_dimensions[CL[k]].width = widths.get(k, 12)
wf.freeze_panes = wf.cell(first, col["product"])
wf.cell(HR - 1, col["road_comb_raw"], "Combined rail + road logistics (TA: col D = road part of combined logistics)").font = f_bold
wf.cell(HR - 1, col["road_only"], "Door-to-door totals (TA: col Q = road only)").font = f_bold
wf.cell(HR - 1, col["packing"], "Cost components (TA: should be per tonne; some respondents gave total amounts)").font = f_bold

# ---------------------------------------------------------------- Calc_Helpers
wc = wb.create_sheet("Calc_Helpers")
wc["A1"] = "Helper columns for Parameter_Ranges: a value is kept only where it qualifies, otherwise left empty (\"\")."
wc["A1"].font = f_bold
helpers = [  # (id, label, source key, condition)
    ("h_road_rate", "Road part rate, per-km rows (Rs/t/km)", "road_rate", None),
    ("h_rail_rate", "Rail part rate, per-km rows (Rs/t/km)", "rail_rate", None),
    ("h_road_rst", "Road part as stated, Rs/t rows (Rs/t)", "road_rst", None),
    ("h_rail_rst", "Rail part as stated, Rs/t rows (Rs/t)", "rail_rst", None),
    ("h_road_typ", "Road part at typical km, per-km rows (Rs/t)", "road_at_typ", None),
    ("h_road_only", "Road-only total, all rows (Rs/t)", "road_only", None),
    ("h_rail_est", "Rail estimate, all rows (Rs/t)", "rail_est", None),
    ("h_diff", "Rail estimate minus road-only, all rows (Rs/t)", "rail_minus_road", None),
    ("h_implied_km", "Implied road km, per-km rows (km)", "implied_km", None),
]
for k in ("packing", "load_orig", "unload_dest", "handling", "first_mile", "last_mile", "warehousing", "insurance", "other_log"):
    helpers.append((f"hA_{k}", f"{dict((c[0], c[1]) for c in cols)[k]} - grade A rows", k, "A"))
    helpers.append((f"hAB_{k}", f"{dict((c[0], c[1]) for c in cols)[k]} - grade A or B rows", k, "AB"))
HC = {}
for j, (hid, lab, src, cond) in enumerate(helpers, start=2):
    c = wc.cell(3, j, lab); c.font = f_hdr; c.fill = fill_hdr; c.alignment = center
    wc.column_dimensions[L(j)].width = 16
    HC[hid] = L(j)
    for n in range(len(firms)):
        fr = first + n; hr = 4 + n
        srcref = f"Firms_Standardized!{CL[src]}{fr}"
        gref = f"Firms_Standardized!{CL['grade']}{fr}"
        if cond is None:
            fm = f'=IF(ISNUMBER({srcref}),{srcref},"")'
        elif cond == "A":
            fm = f'=IF(AND(ISNUMBER({srcref}),{gref}="A"),{srcref},"")'
        else:
            fm = f'=IF(AND(ISNUMBER({srcref}),OR({gref}="A",{gref}="B")),{srcref},"")'
        wc.cell(hr, j, fm).font = f_norm
wc.cell(3, 1, "Firm ID").font = f_hdr; wc.cell(3, 1).fill = fill_hdr
for n in range(len(firms)):
    wc.cell(4 + n, 1, f"=Firms_Standardized!{CL['firm_id']}{first + n}").font = f_norm
wc.row_dimensions[3].height = 90
H_FIRST, H_LAST = 4, 3 + len(firms)

# ---------------------------------------------------------------- Parameter_Ranges
wr = wb.create_sheet("Parameter_Ranges")
wr["A1"] = "Parameter ranges from CostData (indicative only: the TA says the data contain many errors)."; wr["A1"].font = f_title
wr["A2"] = ("Quartiles use QUARTILE (inclusive). Rows that do not qualify are excluded (see Basis). "
            "Small n means wide uncertainty; treat as low / typical / high ranges, not exact values.")
wr["A2"].font = Font(name=F, size=9, italic=True)
rh = ["Parameter", "Unit", "Basis (rows used)", "n", "Min", "P25", "Median", "P75", "Max"]
for j, h in enumerate(rh, start=1):
    c = wr.cell(4, j, h); c.font = f_hdr; c.fill = fill_hdr; c.alignment = center; c.border = box
spec = [
    ("Road part rate, combined logistics", "Rs/t/km", "per-km rows (all 12)", "h_road_rate"),
    ("Rail part rate, combined logistics", "Rs/t/km", "per-km rows (all 12)", "h_rail_rate"),
    ("Road part, combined logistics", "Rs/t", "Rs/t rows (21)", "h_road_rst"),
    ("Rail part, combined logistics", "Rs/t", "Rs/t rows (21)", "h_rail_rst"),
    ("Road part at typical last-mile km (rate x 40 km)", "Rs/t", "per-km rows", "h_road_typ"),
    ("Total cost, road only", "Rs/t", "all firms", "h_road_only"),
    ("Estimated total cost if by rail", "Rs/t", "all firms", "h_rail_est"),
    ("Rail estimate minus road-only total", "Rs/t", "all firms", "h_diff"),
    ("Implied road km (road-only total / road rate)", "km", "per-km rows", "h_implied_km"),
]
nice = {"packing": "Packing", "load_orig": "Loading at origin", "unload_dest": "Unloading at destination",
        "handling": "Handling at railway terminal", "first_mile": "First mile (factory -> railway terminal)",
        "last_mile": "Last mile (destination station -> final destination)", "warehousing": "Warehousing / storage in transit",
        "insurance": "Insurance", "other_log": "Other logistics costs"}
for k, lab in nice.items():
    spec.append((lab, "Rs/t", "grade A firms", f"hA_{k}"))
    spec.append((lab, "Rs/t", "grade A or B firms", f"hAB_{k}"))
for i, (lab, unit, basis, hid) in enumerate(spec, start=5):
    rng = f"Calc_Helpers!${HC[hid]}${H_FIRST}:${HC[hid]}${H_LAST}"
    vals = [lab, unit, basis, f"=COUNT({rng})",
            f'=IF(COUNT({rng})=0,"",MIN({rng}))', f'=IF(COUNT({rng})=0,"",QUARTILE({rng},1))',
            f'=IF(COUNT({rng})=0,"",MEDIAN({rng}))', f'=IF(COUNT({rng})=0,"",QUARTILE({rng},3))',
            f'=IF(COUNT({rng})=0,"",MAX({rng}))']
    for j, v in enumerate(vals, start=1):
        c = wr.cell(i, j, v); c.font = f_norm; c.border = box
        if j >= 5: c.number_format = "#,##0.0" if unit in ("Rs/t/km",) else "#,##0"
wr.column_dimensions["A"].width = 48; wr.column_dimensions["B"].width = 9; wr.column_dimensions["C"].width = 22
for j in range(4, 10): wr.column_dimensions[L(j)].width = 10
gr = 5 + len(spec) + 1
wr.cell(gr, 1, "Quality grades (count of firms)").font = f_bold
for i, gname in enumerate(["A", "B", "C"]):
    wr.cell(gr + 1 + i, 1, f"Grade {gname}").font = f_norm
    wr.cell(gr + 1 + i, 4, f'=COUNTIF(Firms_Standardized!${CL["grade"]}${first}:${CL["grade"]}${last},"{gname}")').font = f_norm
wr.cell(gr + 4, 1, "Firms reporting rail estimate > road-only total").font = f_norm
wr.cell(gr + 4, 4, f'=COUNTIF(Calc_Helpers!${HC["h_diff"]}${H_FIRST}:${HC["h_diff"]}${H_LAST},">0")').font = f_norm
wr.cell(gr + 5, 1, "Firms with both totals").font = f_norm
wr.cell(gr + 5, 4, f'=COUNT(Calc_Helpers!${HC["h_diff"]}${H_FIRST}:${HC["h_diff"]}${H_LAST})').font = f_norm

# ---------------------------------------------------------------- README
wd = wb.create_sheet("README", 0)
lines = [
    ("CostData: standardised version", f_title),
    ("", None),
    ("SOURCE", f_bold),
    ("File: CostData.xlsx, emailed by the supervisor (Prof. Biswajit Mahanty) on 3-Dec-2026 ('Please find attached the cost data Excel sheet').", None),
    ("File properties: creator 'SG LAB', created and modified 25-Aug-2026. One sheet (Sheet1, A1:R56), 5 blocks: CEMENT, STEEL, COAL, Textiles, Electronics.", None),
    ("42 data rows = 33 unique firms (8 firms repeat in 2-3 blocks with identical values; kept once here, blocks listed).", None),
    ("Nature: firm-level survey of logistics costs. No origin, destination, distance, tonnage or date per shipment.", None),
    ("", None),
    ("CLARIFICATIONS", f_bold),
    ("Supervisor (3-Dec-2026): the sheet is final-mile information (truck from source to terminal, or terminal to destination).", None),
    ("Research scholar Ranit Senapati (WhatsApp, 12-Dec-2026):", None),
    ("  1. Col D 'Road - Total Cost' = total road cost when combined (rail + road) logistics is used. Col Q 'Total Cost of Transportation by Road' = cost when only road transport is used.", None),
    ("  2. Small values are in Rs per tonne-km; large values are in Rs per tonne. Average last-mile distance: 30-50 km.", None),
    ("  3. Component columns should have been per tonne, but some respondents gave the total amount.", None),
    ("  4. Exact distances are not available; a range may become available.", None),
    ("  5. 'The data contains a lot of errors, so don't take it too seriously. It is just to give an idea about the real-world values that the model variables can take.'", None),
    ("", None),
    ("UNITS (standardised)", f_bold),
    ("Columns D-F (Road / Rail / Others, combined logistics): per row, values <= 30 are Rs/t/km (12 firms) and values >= 425 are Rs/t (21 firms). No value lies between 30 and 425; road and rail always share the unit in a row.", None),
    ("Firms_Standardized splits them into separate Rs/t/km and Rs/t columns. Per-km road rates are also shown as Rs/t at 30 / 40 / 50 km (last-mile distance, cells H2:J2, editable).", None),
    ("Rail and Others per-km rates are not converted to Rs/t: the sheet gives no rail distance.", None),
    ("Columns Q-R (totals) and all component columns: Rs/t as stated.", None),
    ("Implied road km = road-only total (Rs/t) / road rate (Rs/t/km), per-km rows only: a consistency check, not a measured distance (the total may include non-haul costs).", None),
    ("", None),
    ("QUALITY GRADE (screening rule, chosen for this file; thresholds are not from a published source)", f_bold),
    ("component ratio = (sum of the 9 component columns) / (larger of road-only total and rail estimate).", None),
    ("A: ratio <= 1.10 and insurance <= 20 Rs/t (components consistent with per-tonne totals).", None),
    ("B: ratio <= 1.10 but insurance above 20 Rs/t or blank (components plausible in sum, at least one doubtful item).", None),
    ("C: ratio > 1.10, or no components (components likely totals, not per tonne, as the TA explained).", None),
    ("", None),
    ("FLAGS", f_bold),
    ("LDC Metal: rates 22/30 Rs/t/km far above the other per-km rows (1.2-15). UltraTech packing 1,600 and Maan Steel packing 2,500 Rs/t far above the typical 37-48.", None),
    ("Max Cement insurance 270 / warehousing 350 Rs/t far above typical. Lakh Datar: several components blank. Govind Steel: commodity blank. Several firms: category blank.", None),
    ("Logistics forwarders (Mahakal, Res Trans, Connectiverse, Tejas, MS Logistics) give generic, not shipper-specific, figures.", None),
    ("", None),
    ("SHEETS", f_bold),
    ("Original_As_Received: all 42 rows exactly as received (blue), with block and source row.", None),
    ("Firms_Standardized: one row per firm; blue = as received, grey = formula; units in every header; grade and notes.", None),
    ("Calc_Helpers: qualifying values only, feeding the ranges.", None),
    ("Parameter_Ranges: n, min, P25, median, P75, max per parameter, with the rows used.", None),
    ("", None),
    ("Built by tools/build_costdata_standardized.py from data/raw/costdata/CostData.xlsx; every value in Firms_Standardized was checked against the source after the build.", None),
]
for i, (t, fnt) in enumerate(lines, start=1):
    c = wd.cell(i, 1, t); c.font = fnt or f_norm; c.alignment = Alignment(wrap_text=True, vertical="top")
wd.column_dimensions["A"].width = 160

wb.save(OUT)
print("saved", OUT, "firms", len(firms), "rows", len(rows), "params", len(spec))
