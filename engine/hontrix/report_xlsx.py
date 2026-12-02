"""Detailed findings workbook (V0.17) and method appendix (V0.18)."""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .config import CHECKS, REVIEW_BANDS

FONT = "Arial"
NAVY, TEAL = "0B1F3A", "0EA5A4"
BAND_FILL = {"Critical": "FADBD8", "High": "FDEBD0", "Medium": "D6E4FB", "Low": "EEEEEE"}
INR_FMT = r"[>=10000000]##\,##\,##\,##0;[>=100000]##\,##\,##0;##,##0"
thin = Side(style="thin", color="D0D5DD")
BORDER = Border(top=thin, bottom=thin, left=thin, right=thin)


def _f(bold=False, color="000000", size=10, italic=False):
    return Font(name=FONT, bold=bold, color=color, size=size, italic=italic)


def _hdr(ws, row, headers, widths=None):
    for i, h in enumerate(headers, 1):
        c = ws.cell(row, i, h)
        c.font, c.fill, c.border = _f(True, "FFFFFF"), PatternFill("solid", fgColor=NAVY), BORDER
        c.alignment = Alignment(vertical="center", wrap_text=True)
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = 28


def _title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = _f(True, NAVY, 14)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = _f(False, "555555", 9)


def _fmt_dt(dt, has_time):
    return dt.strftime("%d-%b-%Y %H:%M" if has_time else "%d-%b-%Y") if dt else ""


def build_xlsx(r, path):
    wb = Workbook()
    items = r["items"]
    n = len(items)
    HDR, FIRST = 5, 6
    LAST = max(FIRST, FIRST + n - 1)
    rng = lambda col: f"'All Flags'!${col}${FIRST}:${col}${LAST}"

    # ------------------------------------------------------------------ Summary
    ws = wb.active
    ws.title = "Summary"
    _title(ws, "Disbursement Control Gap Check", f"{r['client']}  |  {r['period_start']:%d-%b-%Y} to {r['period_end']:%d-%b-%Y}  |  Run {r['run_id']}")
    ws["A3"] = "Confidential. Flags are signals for review, not findings of fraud."
    ws["A3"].font = _f(False, "B42318", 9, True)
    kp = [("Payouts analysed", r["n_payouts"], "input"),
          ("Bank debits analysed", r["n_debits"], "input"),
          ("Flagged for review (Critical, High, Medium)", f'=COUNTIF({rng("F")},"Critical")+COUNTIF({rng("F")},"High")+COUNTIF({rng("F")},"Medium")', "f"),
          ("Exposure flagged (Rs)", f'=SUMIFS({rng("D")},{rng("F")},"<>Low")', "inr"),
          ("Bank debits with no approval", f'=COUNTIFS({rng("G")},"*|UNAPPROVED_DEBIT|*",{rng("F")},"<>Low")', "f"),
          ("Low-severity observations", f'=COUNTIF({rng("F")},"Low")', "f")]
    _hdr(ws, 5, ["Key figure", "Value"], [46, 20, 18, 16, 60])
    for i, (lab, val, kind) in enumerate(kp, 6):
        ws.cell(i, 1, lab).font = _f()
        c = ws.cell(i, 2, val)
        c.font = _f(True, "0000FF" if kind == "input" else "000000")
        c.number_format = INR_FMT if kind == "inr" else "#,##0"
        c.alignment = Alignment(horizontal="right")
        for col in (1, 2):
            ws.cell(i, col).border = BORDER
    ws["C6"] = "Blue = taken from the analysed data (hardcoded input). Black = formula over the All Flags sheet."
    ws["C6"].font = _f(False, "555555", 8, True)

    codes = sorted(r["by_code"], key=lambda c: -r["by_code"][c]["exposure"])
    row0 = 14
    ws.cell(row0 - 1, 1, "Exposure by check").font = _f(True, NAVY, 11)
    _hdr(ws, row0, ["Check", "Code", "Items flagged", "Exposure (Rs)", "Blueprint ref"])
    for i, c in enumerate(codes, row0 + 1):
        ws.cell(i, 1, CHECKS[c][1]).font = _f()
        ws.cell(i, 2, c).font = _f(False, "555555", 9)
        a = ws.cell(i, 3, f'=COUNTIFS({rng("G")},"*|"&B{i}&"|*",{rng("F")},"<>Low")')
        b = ws.cell(i, 4, f'=SUMIFS({rng("D")},{rng("G")},"*|"&B{i}&"|*",{rng("F")},"<>Low")')
        a.number_format, b.number_format = "#,##0", INR_FMT
        ws.cell(i, 5, CHECKS[c][0]).font = _f(False, "555555", 9)
        for col in range(1, 6):
            ws.cell(i, col).border = BORDER
            if col in (3, 4):
                ws.cell(i, col).font = _f()
    note = row0 + len(codes) + 2
    ws.cell(note, 1, "One payout can carry several flags, so exposure by check overlaps. Total exposure above counts each item once.").font = _f(False, "555555", 8, True)
    ws.cell(note + 1, 1, "Reviewer column: choose Legit, Suspicious or Needs info on the All Flags sheet; staff can mark joint accounts and known name variants.").font = _f(False, "555555", 8, True)

    # ------------------------------------------------------------------ All Flags
    wa = wb.create_sheet("All Flags")
    _title(wa, "All flagged items, highest risk first", "Reviewer: choose Legit / Suspicious / Needs info from the dropdown in column N. Source rows point to the exact rows in the files you sent.")
    heads = ["Rank", "Item ID", "Type", "Amount (Rs)", "Score", "Band", "Check codes", "Flags", "Loan ID", "Date", "Payee a/c (masked)",
             "Detail", "Source rows", "Reviewer", "Reviewer notes"]
    _hdr(wa, HDR, heads, [6, 14, 8, 14, 7, 10, 30, 38, 12, 17, 16, 70, 40, 14, 30])
    for k, it in enumerate(items, 1):
        row = HDR + k
        vals = [k, it.item_id, it.item_type, it.amount, it.score, it.band, "|" + "|".join(it.codes) + "|", "; ".join(it.labels),
                it.loan_id, _fmt_dt(it.dt, r["has_time"] or it.item_type == "debit"), it.payee, " ".join(f.detail for f in it.findings),
                "; ".join(it.src), None, None]
        for ci, v in enumerate(vals, 1):
            c = wa.cell(row, ci, v)
            c.font, c.border = _f(), BORDER
            c.alignment = Alignment(vertical="top", wrap_text=ci in (8, 12, 13))
        wa.cell(row, 4).number_format = INR_FMT
        wa.cell(row, 6).fill = PatternFill("solid", fgColor=BAND_FILL[it.band])
        wa.cell(row, 5).font = _f(True)
    dv = DataValidation(type="list", formula1='"Legit,Suspicious,Needs info"', allow_blank=True)
    wa.add_data_validation(dv)
    dv.add(f"N{FIRST}:N{LAST}")
    wa.freeze_panes = f"C{FIRST}"
    wa.auto_filter.ref = f"A{HDR}:O{LAST}"

    # ------------------------------------------------------------------ one sheet per check
    for code in codes + sorted(c for c in {c for i in items for c in i.codes} if c not in codes):
        fl = [(it, f) for it in items for f in it.findings if f.code == code]
        if not fl:
            continue
        wc = wb.create_sheet(code[:31])
        _title(wc, f"{CHECKS[code][1]}  ({CHECKS[code][0]})", f"Recommended control: {CHECKS[code][3]}")
        ekeys = []
        for _, f in fl:
            for k in f.evidence:
                if k not in ekeys:
                    ekeys.append(k)
        heads = ["Item ID", "Amount (Rs)", "Score", "Band", "Detail"] + [k.replace("_", " ").capitalize() for k in ekeys] + ["Source rows", "Reviewer"]
        _hdr(wc, 4, heads, [14, 14, 7, 10, 70] + [18] * len(ekeys) + [40, 14])
        for i, (it, f) in enumerate(sorted(fl, key=lambda x: (-x[0].score, -x[0].amount)), 5):
            vals = [it.item_id, it.amount, it.score, it.band, f.detail] + [f.evidence.get(k, "") for k in ekeys] + ["; ".join(f.src), None]
            for ci, v in enumerate(vals, 1):
                c = wc.cell(i, ci, v)
                c.font, c.border = _f(), BORDER
                c.alignment = Alignment(vertical="top", wrap_text=ci in (5, len(vals) - 1))
                if isinstance(v, float) and ci > 5:
                    c.number_format = "#,##0.##"
            wc.cell(i, 2).number_format = INR_FMT
            wc.cell(i, 4).fill = PatternFill("solid", fgColor=BAND_FILL[it.band])
        dv2 = DataValidation(type="list", formula1='"Legit,Suspicious,Needs info"', allow_blank=True)
        wc.add_data_validation(dv2)
        dv2.add(f"{get_column_letter(len(heads))}5:{get_column_letter(len(heads))}{4 + len(fl)}")
        wc.freeze_panes = "B5"

    # ------------------------------------------------------------------ Data Quality
    wq = wb.create_sheet("Data Quality")
    _title(wq, "Data quality notes", "Rows marked 'excluded' were left out of the analysis. Everything else was analysed as received.")
    _hdr(wq, 4, ["File", "Field", "Issue", "Rows affected", "Excluded?", "Example source rows"], [12, 20, 70, 14, 12, 30])
    if not r["issues"]:
        wq.cell(5, 1, "No data quality issues found.").font = _f()
    for i, e in enumerate(r["issues"], 5):
        for ci, v in enumerate([e["table"], e["field"], e["issue"], e["count"], "Yes" if e["quarantined"] else "No", ", ".join(f"r{x}" for x in e["rows"])], 1):
            c = wq.cell(i, ci, v)
            c.font, c.border = _f(), BORDER
    bi = r["bank_info"]
    k = 6 + len(r["issues"])
    for lab, v in [("Bank rows that were not transactions (headers, summaries)", bi["n_nontxn"]),
                   ("Small non-payout debits ignored by narration (bank charges, GST ...)", bi["n_ignored"]),
                   ("Total value of ignored debits (Rs)", round(bi["ignored_total"], 2)),
                   ("Approved payouts outside the statement window (not reconciled forward)", r["out_of_window"])]:
        wq.cell(k, 3, lab).font = _f()
        c = wq.cell(k, 4, v)
        c.font = _f(True, "0000FF")
        k += 1

    # ------------------------------------------------------------------ Method
    wm = wb.create_sheet("Method")
    _title(wm, "Method appendix", "What was run, on which data, with which thresholds. Re-running the same files and thresholds reproduces this Run ID.")
    wm.column_dimensions["A"].width = 38
    wm.column_dimensions["B"].width = 100
    rows = [("Run ID", r["run_id"]), ("Engine version", r["version"]), ("Generated", r["generated"].strftime("%d-%b-%Y %H:%M")),
            ("Client", r["client"]), ("Payout period", f"{r['period_start']:%d-%b-%Y} to {r['period_end']:%d-%b-%Y}"),
            ("Bank statement window", f"{r['stmt_min']:%d-%b-%Y} to {r['stmt_max']:%d-%b-%Y}" if r["stmt_min"] else "n/a")]
    for t in r["tables"]:
        rows.append((f"Input: {t.entity}", f"{t.file}  |  SHA-256 {t.sha256}  |  {len(t.records)} data rows, header at row {t.header_row}"))
    for t in r["tables"]:
        rows.append((f"Column mapping: {t.entity}", "; ".join(f"{k} <- '{v}'" for k, v in t.mapping.items())))
    rows.append(("Reconciliation matches", ", ".join(f"{k}: {v}" for k, v in r["match_methods"].items()) or "none"))
    cfg = r["cfg"]
    for key in ["name_match_threshold", "duplicate_window_days", "duplicate_account_window_days", "account_burst_count",
                "account_burst_minutes", "book_burst_min_count", "book_burst_sigma", "off_hours_start", "off_hours_end",
                "high_value_new_payee", "amount_tolerance", "recon_date_window_days", "unmatched_payout_grace_days",
                "shared_account_min_borrowers", "secondary_weight", "ignore_debit_max_amount"]:
        rows.append((f"Threshold: {key}", getattr(cfg, key)))
    rows.append(("Approved statuses", ", ".join(cfg.approved_statuses)))
    rows.append(("Ignored debit narration patterns", ", ".join(cfg.ignore_debit_patterns)))
    row = 4
    for a, b in rows:
        wm.cell(row, 1, a).font = _f(True)
        c = wm.cell(row, 2, b)
        c.font = _f(color="0000FF" if a.startswith("Threshold") else "000000")
        c.alignment = Alignment(wrap_text=True, vertical="top")
        row += 1
    row += 1
    wm.cell(row, 1, "Risk weights").font = _f(True, NAVY, 11)
    row += 1
    _hdr(wm, row, ["Check (code)", "Weight  |  ref  |  control"])
    for code, (ref, label, _, ctl) in CHECKS.items():
        row += 1
        wm.cell(row, 1, f"{label} ({code})").font = _f()
        wm.cell(row, 2, f"{cfg.weights[code]:g}  |  {ref}  |  {ctl}").font = _f()
        wm.cell(row, 2).alignment = Alignment(wrap_text=True)
    row += 2
    wm.cell(row, 1, "Score = strongest weight + secondary weight x sum of other weights, capped at 100. Bands: Critical 80+, High 60-79, Medium 35-59, Low below 35.").font = _f(False, "555555", 9, True)
    row += 2
    wm.cell(row, 1, "Assumptions and known limits").font = _f(True, NAVY, 11)
    limits = [
        "Every bank debit in the statement, apart from small ignored charges, is expected to be a payout. Add client-specific narration patterns to the ignore list for other recurring debits.",
        "A debit is 'approved' only if it matches a payout whose approval status is in the approved list (or has an approver when no status column exists).",
        "Matching is by UTR first, then by amount within the tolerance and date window. Payouts or debits dropped by the data quality gate can appear as unmatched.",
        "Name match uses token similarity after removing titles, initials and common spelling variants. It is a review aid; the threshold is tunable and false positives are expected on unusual names.",
        "Payee account numbers read from spreadsheets stored as numbers can lose digits beyond 15; export account columns as text.",
        "Bank statement header names for HDFC, ICICI, SBI and Axis are best-effort templates; the generic mapper and saved client templates cover other layouts.",
        "Only data in the three files is analysed. Nothing was verified with banks or borrowers, and no flag is a finding of fraud.",
    ]
    for t in limits:
        row += 1
        c = wm.cell(row, 1, t)
        c.font = _f(size=9)
        wm.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        wm.row_dimensions[row].height = 28
    wb.save(path)
    return path
