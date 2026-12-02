"""Executive summary PDF (V0.16) with method appendix (V0.18) in the Hontrix template (V0.19)."""
from __future__ import annotations

from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .checks import inr
from .config import CHECKS

NAVY, TEAL = colors.HexColor("#0B1F3A"), colors.HexColor("#0EA5A4")
RED, AMBER, BLUE, GREY = colors.HexColor("#DC2626"), colors.HexColor("#F59E0B"), colors.HexColor("#2563EB"), colors.HexColor("#6B7280")
LIGHT = colors.HexColor("#F3F5F8")
BAND_COL = {"Critical": RED, "High": AMBER, "Medium": BLUE, "Low": GREY}

S = {
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=13, textColor=NAVY, spaceBefore=8, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9, leading=12.5, textColor=colors.HexColor("#1F2937")),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=7.5, leading=10, textColor=GREY),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8, leading=10),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8, leading=10),
    "bul": ParagraphStyle("bul", fontName="Helvetica", fontSize=9, leading=12.5, leftIndent=10, bulletIndent=0),
    "right": ParagraphStyle("right", fontName="Helvetica", fontSize=8, leading=10, alignment=TA_RIGHT),
}


def rs(x):
    return f"Rs {inr(x)}"


def rs_short(x):
    if x >= 1e7:
        return f"Rs {x / 1e7:.2f} cr"
    if x >= 1e5:
        return f"Rs {x / 1e5:.1f} L"
    return rs(x)


def P(t, st="body"):
    return Paragraph(t, S[st])


def _banner(r):
    k = ParagraphStyle("bk", fontName="Helvetica", fontSize=9, leading=12, textColor=colors.white)
    t1 = ParagraphStyle("bt", fontName="Helvetica-Bold", fontSize=20, leading=26, textColor=colors.white)
    k2 = ParagraphStyle("bs", fontName="Helvetica", fontSize=9, leading=12, textColor=colors.HexColor("#CBD5E1"))
    t = Table([[Paragraph("HONTRIX PAY  |  GAP CHECK", k)], [Paragraph("Disbursement Control Gap Check", t1)],
               [Paragraph(f'{escape(r["client"])}  |  {r["period_start"]:%d %b %Y} to {r["period_end"]:%d %b %Y}  |  Run {r["run_id"]}', k2)]],
              colWidths=[174 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("LEFTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (-1, 0), 10),
                           ("TOPPADDING", (0, 1), (-1, 1), 4), ("BOTTOMPADDING", (0, 1), (-1, 1), 4),
                           ("BOTTOMPADDING", (0, -1), (-1, -1), 12), ("LINEBELOW", (0, -1), (-1, -1), 3, TEAL)]))
    return t


def _kpis(r):
    cells = [(f"{r['n_payouts']:,}", "Payouts analysed", NAVY), (f"{r['n_flagged']:,}", "Flagged for review", AMBER),
             (rs_short(r["exposure"]), "Exposure flagged", RED), (f"{r['n_unapproved']:,}", "Debits with no approval", RED if r["n_unapproved"] else TEAL)]
    t = Table([[P(f'<font size="17" color="{c.hexval().replace("0x", "#")}"><b>{escape(v)}</b></font>') for v, _, c in cells],
               [P(f'<font size="8" color="#6B7280">{l}</font>') for _, l, _ in cells]], colWidths=[43.5 * mm] * 4)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D5DD")),
                           ("LINEAFTER", (0, 0), (-2, -1), 0.5, colors.white), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, 1), (-1, 1), 8)]))
    return t


def _bars(r):
    codes = sorted(r["by_code"], key=lambda c: -r["by_code"][c]["exposure"])[:10]
    if not codes:
        return P("No items reached Medium severity or above.")
    rowh, lab_w, bar_w = 15, 62 * mm, 82 * mm
    h = rowh * len(codes) + 6
    d = Drawing(174 * mm, h)
    mx = max(r["by_code"][c]["exposure"] for c in codes) or 1
    for i, c in enumerate(codes):
        y = h - (i + 1) * rowh
        w = max(2, bar_w * r["by_code"][c]["exposure"] / mx)
        wt = r["cfg"].weights[c]
        col = RED if wt >= 80 else AMBER if wt >= 55 else BLUE if wt >= 35 else GREY
        d.add(String(0, y + 4, CHECKS[c][1][:44], fontName="Helvetica", fontSize=8, fillColor=colors.HexColor("#1F2937")))
        d.add(Rect(lab_w, y + 1, w, 10, fillColor=col, strokeColor=None))
        d.add(String(lab_w + w + 4, y + 4, f"{rs_short(r['by_code'][c]['exposure'])}  ({r['by_code'][c]['count']})", fontName="Helvetica", fontSize=7.5,
                     fillColor=GREY))
    return d


def _findings_text(r):
    lines = []
    bc = r["by_code"]
    if bc.get("UNAPPROVED_DEBIT"):
        e = bc["UNAPPROVED_DEBIT"]
        lines.append(f"<b>{e['count']} bank debit(s) worth {rs(e['exposure'])} have no approved payout behind them.</b> "
                     "A debit with no approval is the signature of a bypass, such as stolen credentials used against the bank payout API.")
    for code, txt in [("ACCT_MISMATCH", "payout(s) went to an account that differs from the KYC record"),
                      ("SHARED_ACCT", "payout(s) went to an account that also served other borrowers"),
                      ("NO_LOAN_RECORD", "payout(s) have no loan in the sanction master"),
                      ("OVER_SANCTION", "payout(s) exceed the sanctioned amount"),
                      ("CUM_OVER_SANCTION", "payout(s) push cumulative disbursement past the sanction"),
                      ("DUPLICATE", "payout(s) repeat an earlier payout"),
                      ("UNMATCHED_PAYOUT", "approved payout(s) never appear as a bank debit"),
                      ("AMOUNT_MISMATCH", "payout(s) were debited for a different amount than approved")]:
        if bc.get(code):
            e = bc[code]
            lines.append(f"<b>{e['count']}</b> {txt} ({rs(e['exposure'])}).")
    if not lines:
        lines.append("No payout reached Medium severity or above in this period.")
    return lines


def _tbl(data, widths, header=True, zebra=True, extra=None):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#D0D5DD")), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    if zebra:
        st += [("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, LIGHT])]
    t.setStyle(TableStyle(st + (extra or [])))
    return t


def build_pdf(r, path):
    def deco(c, doc):
        c.saveState()
        c.setFont("Helvetica", 7)
        c.setFillColor(GREY)
        c.drawString(18 * mm, 10 * mm, f"Hontrix Finance Technology  |  CONFIDENTIAL  |  Run {r['run_id']}")
        c.drawRightString(192 * mm, 10 * mm, f"Page {doc.page}")
        c.setStrokeColor(TEAL)
        c.setLineWidth(1.2)
        c.line(18 * mm, 14 * mm, 192 * mm, 14 * mm)
        c.restoreState()

    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm, bottomMargin=20 * mm,
                            title=f"Gap Check {r['run_id']}", author="Hontrix Finance Technology")
    st = []
    st += [_banner(r), Spacer(1, 8), _kpis(r), Spacer(1, 6)]
    st.append(P("What we found", "h1"))
    st.append(P(f"We analysed <b>{r['n_payouts']:,}</b> payouts and <b>{r['n_debits']:,}</b> bank debits between "
                f"{r['period_start']:%d %b %Y} and {r['period_end']:%d %b %Y}, checking each payout against the sanction master and each bank debit "
                f"against an approved payout. <b>{r['n_flagged']}</b> items need review"
                + (f" and a further {r['n_low']} low-severity observations are in the workbook." if r["n_low"] else ".")))
    st.append(Spacer(1, 3))
    for ln in _findings_text(r):
        st.append(Paragraph(ln, S["bul"], bulletText="\u2022"))
    st.append(P("Exposure by check", "h1"))
    st.append(_bars(r))
    st.append(P("Bars show the value of flagged items per check; the number in brackets is the count. One item can carry several flags, so bars overlap.", "small"))

    top = [i for i in r["items"] if i.needs_review][:12]
    data = [["Item", "Amount (Rs)", "What was flagged", "Score", "Band"]]
    extra = []
    for k, it in enumerate(top, 1):
        data.append([P(escape(it.item_id), "cellb"), P(inr(it.amount), "right"), P(escape("; ".join(it.labels)), "cell"), str(it.score), it.band])
        extra.append(("TEXTCOLOR", (4, k), (4, k), BAND_COL[it.band]))
        extra.append(("FONTNAME", (4, k), (4, k), "Helvetica-Bold"))
    st.append(P("Top findings", "h1"))
    if top:
        st.append(_tbl(data, [24 * mm, 26 * mm, 90 * mm, 14 * mm, 20 * mm], extra=extra))
        st.append(P(f"Showing {len(top)} of {r['n_flagged']} items for review. The full list, with evidence fields, source rows and a blank Reviewer column, is in the findings workbook.", "small"))
    else:
        st.append(P("Nothing to list."))

    st.append(P("Recommended controls", "h1"))
    seen, rec = set(), []
    for c in sorted(r["by_code"], key=lambda c: -r["by_code"][c]["exposure"]):
        ctl = CHECKS[c][3]
        if ctl not in seen:
            seen.add(ctl)
            rec.append(ctl)
    for ctl in rec[:7]:
        st.append(Paragraph(escape(ctl), S["bul"], bulletText="\u2022"))
    if not rec:
        st.append(P("No control gaps were evidenced by this period's data."))
    st.append(Spacer(1, 6))
    st.append(P("Flags are signals for review, not findings of fraud. Client staff should mark each item Legit, Suspicious or Needs info in the workbook before any conclusion is drawn.", "small"))

    # ---------------------------------------------------------------- appendix
    st.append(PageBreak())
    st.append(P("Method appendix", "h1"))
    meta = [["Run ID", r["run_id"]], ["Engine version", r["version"]], ["Generated", r["generated"].strftime("%d %b %Y %H:%M")],
            ["Payout period", f"{r['period_start']:%d %b %Y} to {r['period_end']:%d %b %Y}"],
            ["Statement window", f"{r['stmt_min']:%d %b %Y} to {r['stmt_max']:%d %b %Y}" if r["stmt_min"] else "n/a"],
            ["Loans in sanction master", f"{r['n_loans']:,}"],
            ["Payouts matched to a bank debit", f"{r['n_matched']:,} (" + ", ".join(f"{k} {v}" for k, v in r["match_methods"].items()) + ")"]]
    st.append(_tbl([[P(a, "cellb"), P(escape(str(b)), "cell")] for a, b in meta], [48 * mm, 126 * mm], header=False))
    st.append(P("Input files (SHA-256)", "h1"))
    st.append(_tbl([[P(f"{t.entity}: {escape(t.file)}", "cellb"), P(f'<font name="Courier" size="6.5">{t.sha256}</font>', "cell")] for t in r["tables"]],
                   [48 * mm, 126 * mm], header=False))
    st.append(P("Thresholds and weights", "h1"))
    cfg = r["cfg"]
    th = [["Parameter", "Value"]] + [[k, str(getattr(cfg, k))] for k in ["name_match_threshold", "duplicate_window_days", "duplicate_account_window_days",
          "account_burst_count", "account_burst_minutes", "book_burst_min_count", "off_hours_start", "off_hours_end", "high_value_new_payee",
          "amount_tolerance", "recon_date_window_days", "unmatched_payout_grace_days"]]
    wt = [["Check", "Ref", "Weight"]] + [[CHECKS[c][1], CHECKS[c][0], f"{cfg.weights[c]:g}"] for c in CHECKS]
    two = Table([[_tbl(th, [42 * mm, 24 * mm]), _tbl(wt, [48 * mm, 12 * mm, 14 * mm])]], colWidths=[72 * mm, 102 * mm])
    two.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    st.append(two)
    st.append(P("Score = strongest weight + 0.35 x the sum of the other weights, capped at 100. Critical 80+, High 60-79, Medium 35-59, Low below 35.", "small"))
    st.append(P("Data quality", "h1"))
    if r["issues"]:
        dq = [["File", "Field", "Issue", "Rows"]] + [[e["table"], e["field"], P(escape(e["issue"]), "cell"), str(e["count"])] for e in r["issues"][:14]]
        st.append(_tbl(dq, [18 * mm, 30 * mm, 112 * mm, 14 * mm]))
    else:
        st.append(P("No data quality issues found."))
    bi = r["bank_info"]
    st.append(P(f"{bi['n_ignored']} small debits (Rs {inr(bi['ignored_total'])}) were ignored as bank charges by narration; {r['out_of_window']} approved payouts fall outside the statement window and were not reconciled forward.", "small"))
    st.append(P("Assumptions and known limits", "h1"))
    for t in ["Every bank debit other than small ignored charges is expected to be a payout; client-specific recurring debits can be added to the ignore list.",
              "A debit is approved only if it matches a payout with an approved status (or an approver where no status column exists).",
              "Matching is by UTR first, then amount within tolerance and date window. Rows dropped by the data quality gate can appear as unmatched.",
              "Name matching is a review aid based on token similarity; expect false positives on unusual names and tune the threshold per client.",
              "Only the three supplied files were analysed. Nothing was verified with banks or borrowers."]:
        st.append(Paragraph(escape(t), S["bul"], bulletText="\u2022"))
    doc.build(st, onFirstPage=deco, onLaterPages=deco)
    return path
