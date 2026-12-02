"""Extra synthetic datasets with different column headings and formats, to test the importers and mapper."""
from __future__ import annotations

import csv
import json
import random
from datetime import timedelta
from pathlib import Path

from openpyxl import Workbook

from .synth import _inr2, generate

NO_TIME_CASES = {"VELOCITY_ACCT", "VELOCITY_BOOK", "OFF_HOURS"}


def _bank_rows(raw, narr, seed):
    rng = random.Random(seed)
    rows = [(d["date"], narr(d), d["utr"], d["amount"], 0.0) for d in raw["debits"]]
    d = raw["start"]
    while d <= raw["end"]:
        if d.day == 1:
            rows += [(d, "SMS ALERT CHARGES", "", 590.0, 0.0), (d, "GST ON BANK CHARGES", "", 106.2, 0.0)]
        if d.weekday() == 0:
            rows.append((d, "NEFT CR-HEAD OFFICE FUNDING", "N" + str(rng.randint(10**9, 10**10)), 0.0, 5_000_000.0))
        d += timedelta(days=1)
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


def _xlsx(path, rows, text_cols=()):
    wb = Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
        for c in text_cols:
            if c < len(r) and isinstance(r[c], str):
                ws.cell(ws.max_row, c + 1).number_format = "@"
    wb.save(path)


def _csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)


def _truth(raw, drop_codes=()):
    out = []
    for c in raw["truth"]:
        c = dict(c)
        if c.get("expected"):
            c["expected"] = [x for x in c["expected"] if x not in drop_codes]
            if not c["expected"] and "must_not" not in c:
                continue
        out.append(c)
    return out


def _save_truth(folder, cases, note):
    (folder / "ground_truth.json").write_text(json.dumps(dict(note=note, cases=cases), indent=2), encoding="utf-8")


# ---------------------------------------------------------------- B: ICICI-style, Excel, different headings
def nbfc_b(out, seed=11):
    raw = generate(Path(out) / "_tmp", seed=seed, n_loans=900, raw=True)
    f = Path(out) / "1_nbfc_b_icici_excel"; f.mkdir(parents=True, exist_ok=True)
    _xlsx(f / "loan_sanctions.xlsx", [["LAN", "Applicant Name", "Bank Account No", "IFSC Code", "Loan Amount", "Sanction Dt"]] +
          [[l["loan_id"], l["name"], l["acct"], l["ifsc"], l["sanctioned"], l["sanction_date"].strftime("%d-%m-%Y")] for l in raw["loans"]], text_cols=(2,))
    _xlsx(f / "disbursement_register.xlsx", [["Voucher No", "LAN", "Net Amount", "Disbursement Date", "Beneficiary Account No", "Beneficiary IFSC",
                                              "Account Holder Name", "Status", "Checker", "Bank Ref No", "Remarks"]] +
          [[p["payout_id"], p["loan_id"], f"Rs. {_inr2(p['amount'])}", p["dt"].strftime("%d-%m-%Y %H:%M"), p["acct"], p["ifsc"], p["name"],
            p["status"].title(), p["approved_by"], p["utr"], ""] for p in sorted(raw["payouts"], key=lambda x: x["dt"])], text_cols=(4,))
    rows = _bank_rows(raw, lambda d: f"IMPS/P2A/{d['utr']}/BENEFICIARY" if d["utr"].isdigit() else f"NEFT-{d['utr']}-BENEFICIARY", seed)
    bal, body = 90_000_000.0, []
    for i, (dt, narr, ref, wd, dp) in enumerate(rows, 1):
        bal += dp - wd
        body.append([i, dt.strftime("%d-%m-%Y"), dt.strftime("%d-%m-%Y"), narr, wd or None, dp or None, round(bal, 2)])
    _xlsx(f / "icici_statement.xlsx", [["ICICI Bank Limited"], ["Account Number: XXXXXXXX4521  |  Branch: Kadapa"],
          [f"Statement of transactions from {raw['start']:%d-%m-%Y} to {raw['end']:%d-%m-%Y}"], [],
          ["S No.", "Value Date", "Transaction Date", "Transaction Remarks", "Withdrawal Amount (INR)", "Deposit Amount (INR)", "Balance (INR)"]] + body)
    _save_truth(f, _truth(raw), "Full fraud set with time of day. Use bank layout: ICICI (or auto-detect).")
    return f, "icici"


# ---------------------------------------------------------------- C: SBI-style CSV, dates without time
def nbfc_c(out, seed=21):
    raw = generate(Path(out) / "_tmp", seed=seed, n_loans=700, raw=True)
    f = Path(out) / "2_nbfc_c_sbi_csv_no_time"; f.mkdir(parents=True, exist_ok=True)
    _csv(f / "customer_master.csv", [["Agreement No", "Customer Name", "Account Number", "IFSC", "Sanctioned Amount"]] +
         [[l["loan_id"], l["name"].upper(), l["acct"], l["ifsc"], _inr2(l["sanctioned"])] for l in raw["loans"]])
    _csv(f / "payout_register.csv", [["Payout Reference", "Agreement No", "Amount", "Payout Date", "Beneficiary Account", "Beneficiary IFSC",
                                      "Beneficiary Name", "Approval State", "Approved By", "UTR"]] +
         [[p["payout_id"], p["loan_id"], _inr2(p["amount"]), p["dt"].strftime("%d %b %Y"), p["acct"], p["ifsc"], p["name"],
           p["status"], p["approved_by"], p["utr"]] for p in sorted(raw["payouts"], key=lambda x: x["dt"])])
    rows = _bank_rows(raw, lambda d: f"BY TRANSFER-IMPS/{d['utr']}/PAYEE" if d["utr"].isdigit() else f"NEFT DR-{d['utr']}-PAYEE", seed)
    bal = 80_000_000.0
    out_rows = [["STATE BANK OF INDIA"], ["Account Name : XYZ FINANCE LTD"], ["Account Number : 00000012345678901"], [],
                ["Txn Date", "Value Date", "Description", "Ref No./Cheque No.", "Debit", "Credit", "Balance"]]
    for dt, narr, ref, wd, dp in rows:
        bal += dp - wd
        out_rows.append([dt.strftime("%d %b %Y"), dt.strftime("%d %b %Y"), narr, ref, _inr2(wd) if wd else "", _inr2(dp) if dp else "", _inr2(bal)])
    out_rows += [[], ["**** End of statement ****"]]
    _csv(f / "sbi_statement.csv", out_rows)
    _save_truth(f, _truth(raw, NO_TIME_CASES), "Payout dates have no time, so burst and off-hours checks cannot run (the report says so). Bank layout: SBI.")
    return f, "sbi"


# ---------------------------------------------------------------- D: clean book, nothing should be flagged
def nbfc_d(out, seed=31):
    raw = generate(Path(out) / "_tmp", seed=seed, n_loans=800, plant=False, raw=True)
    f = Path(out) / "3_nbfc_d_clean_book"; f.mkdir(parents=True, exist_ok=True)
    _csv(f / "sanctions.csv", [["Loan ID", "Borrower Name", "KYC Account", "KYC IFSC", "Sanctioned Amount"]] +
         [[l["loan_id"], l["name"], l["acct"], l["ifsc"], l["sanctioned"]] for l in raw["loans"]])
    _xlsx(f / "payouts.xlsx", [["Payout ID", "Loan ID", "Amount", "Payout Date Time", "Payee Account", "Payee IFSC", "Bank Returned Name",
                                "Approval Status", "Approved By", "UTR"]] +
          [[p["payout_id"], p["loan_id"], p["amount"], p["dt"], p["acct"], p["ifsc"], p["name"], p["status"], p["approved_by"], p["utr"]]
           for p in sorted(raw["payouts"], key=lambda x: x["dt"])], text_cols=(4,))
    rows = _bank_rows(raw, lambda d: f"IMPS-{d['utr']}-PAYEE", seed)
    bal, body = 70_000_000.0, [["Date", "Narration", "Chq./Ref.No.", "Value Dt", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"]]
    for dt, narr, ref, wd, dp in rows:
        bal += dp - wd
        body.append([dt.strftime("%d/%m/%y"), narr, ref, dt.strftime("%d/%m/%y"), _inr2(wd) if wd else "", _inr2(dp) if dp else "", _inr2(bal)])
    _csv(f / "bank_statement.csv", body)
    _save_truth(f, [], "Clean book: the report should show no review items and the green headline.")
    return f, "hdfc"


# ---------------------------------------------------------------- E: messy data quality
def nbfc_e(out, seed=41):
    raw = generate(Path(out) / "_tmp", seed=seed, n_loans=600, raw=True)
    rng = raw["rng"]
    f = Path(out) / "4_nbfc_e_messy_data"; f.mkdir(parents=True, exist_ok=True)
    sanc = [[l["loan_id"], l["name"], l["acct"], l["ifsc"], _inr2(l["sanctioned"])] for l in raw["loans"]]
    sanc += [sanc[3][:4] + ["99,00,000.00"], sanc[9][:4] + ["1,00,000.00"]]                      # conflicting duplicate loans
    _csv(f / "sanction_export.csv", [["Loan Number", "Customer Name", "Bank Account", "IFSC Code", "Sanctioned Amount (Rs)"]] + sanc)
    pays = []
    for i, p in enumerate(sorted(raw["payouts"], key=lambda x: x["dt"])):
        acct, ifsc, amt, dt = p["acct"], p["ifsc"], _inr2(p["amount"]), p["dt"].strftime("%d/%m/%Y %H:%M")
        if i % 97 == 0 and len(acct) == 12:
            acct = f"{int(acct) / 1e11:.11f}E+11"                                                  # Excel scientific notation text
        if i % 61 == 0:
            ifsc = ifsc.lower().replace("0", "O", 1)                                                # lower case and letter O for zero
        if i in (40, 140, 240, 340, 440):
            dt = rng.choice(["31/02/2026 10:00", "N/A", "", "32/13/2026"])
        if i in (50, 150, 250):
            amt = rng.choice(["abc", "0", ""])
        if i in (60, 160, 260, 360):
            acct = ""
        pays.append([p["payout_id"], p["loan_id"], amt, dt, acct, ifsc, p["name"], p["status"], p["approved_by"], p["utr"]])
    pays += [pays[5], pays[15], pays[25]]                                                           # duplicated rows
    for k in (30, 90, 300, 500):
        pays.insert(k, [""] * 10)                                                                   # blank lines
    _csv(f / "payout_register.csv", [["Payout ID", "Loan Number", "Amount", "Date", "Beneficiary A/c", "Beneficiary IFSC", "Name Returned",
                                      "Approval Status", "Approver", "UTR"]] + pays)
    rows = _bank_rows(raw, lambda d: f"IMPS-{d['utr']}-PAYEE", seed)
    bal, body = 60_000_000.0, [["Date", "Narration", "Chq./Ref.No.", "Value Dt", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"]]
    for dt, narr, ref, wd, dp in rows:
        bal += dp - wd
        body.append([dt.strftime("%d/%m/%y"), narr, ref, dt.strftime("%d/%m/%y"), _inr2(wd) if wd else "", _inr2(dp) if dp else "", _inr2(bal)])
    body.insert(40, ["32/13/26", "IMPS-999999999999-UNKNOWN", "999999999999", "", "75,000.00", "", ""])        # unreadable date with an amount
    body += [[], ["Statement summary: closing balance as above"]]
    _csv(f / "bank_statement.csv", body)
    _save_truth(f, [], "No answer key. Expect a long data-quality list (duplicate loan and payout IDs, unreadable dates and amounts, blank accounts). "
                       "Payouts excluded by the quality gate leave their bank debits without a payout, so 8 extra unapproved debits appear on top of "
                       "the 6 real ones (14 in total), and 4 blank-account payouts show as account mismatches. That is expected here.")
    return f, "hdfc"


README = """HONTRIX PAY - EXTRA SAMPLE DATASETS
====================================
Each folder holds the three files a lender would send, in a different layout from the first demo set.
Use the web interface (python -m hontrix ui): pick the bank layout shown below, drop in the three files, run.

1_nbfc_b_icici_excel      Excel files, different headings (LAN, Voucher No, Bank Ref No ...), amounts written as "Rs. 1,50,000.00",
                          ICICI-style statement with a preamble and S No. column.          Bank layout: ICICI
2_nbfc_c_sbi_csv_no_time  CSV files, SBI-style statement, dates like "28 Aug 2026", payout dates have NO time of day. The report
                          notes that burst and off-hours checks were skipped.               Bank layout: SBI
3_nbfc_d_clean_book       No fraud planted. Expect no items to review and the green headline "Every bank debit traces to an approved payout".
                                                                                           Bank layout: HDFC
4_nbfc_e_messy_data       Deliberately dirty: blank lines, duplicated rows, impossible dates, bad amounts, missing accounts,
                          scientific-notation account numbers, lower-case IFSC. Check Method and data > Data quality.  Bank layout: HDFC

What the engine should report (so you can check your own run):
  1  987 payouts, 43 items for review, 6 debits with no approval, every planted case found
  2  787 payouts, 38 items for review, 6 debits with no approval, no time-of-day note shown in Data quality
  3  800 payouts, 0 items for review
  4  679 payouts, 55 items for review, 14 unapproved debits (6 real + 8 caused by rows the quality gate excluded)

Folders 1 and 2 include ground_truth.json (the answer key). Folder 1 should find every planted case; folder 2 every case that
does not need a time of day. All data is invented.
"""


def build_all(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    made = [fn(out) for fn in (nbfc_b, nbfc_c, nbfc_d, nbfc_e)]
    import shutil
    shutil.rmtree(out / "_tmp", ignore_errors=True)
    (out / "README.txt").write_text(README, encoding="utf-8")
    return made
