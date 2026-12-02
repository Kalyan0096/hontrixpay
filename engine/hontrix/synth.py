"""Synthetic NBFC dataset with planted fraud and decoys, plus ground truth for the acceptance test."""
from __future__ import annotations

import csv
import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

FIRST = ["Ravi", "Suresh", "Lakshmi", "Venkata", "Srinivas", "Anitha", "Mohammad", "Shaik", "Ramesh", "Sunitha", "Prasad", "Kiran",
         "Naveen", "Padmavathi", "Rajesh", "Swathi", "Harish", "Madhavi", "Ganesh", "Divya", "Ashok", "Bhavani", "Chandra",
         "Sandeep", "Rekha", "Mahesh", "Jyothi", "Nagaraju", "Sravani", "Manoj"]
LAST = ["Kumar", "Reddy", "Naidu", "Babu", "Rao", "Sharma", "Prasad", "Varma", "Chowdary", "Yadav", "Goud", "Setty", "Khan",
        "Begum", "Devi", "Raju", "Murthy", "Sai", "Teja", "Patel"]
BANKS = ["HDFC", "ICIC", "SBIN", "UTIB", "KKBK", "IDIB"]
SANCTIONS = [50000, 75000, 100000, 125000, 150000, 200000, 250000, 275000]
APPROVERS = ["ops.anita", "ops.kiran", "ops.salma", "ops.venu"]


def _inr2(x):
    s = f"{x:.2f}"
    whole, dec = s.split(".")
    if len(whole) > 3:
        h, t = whole[:-3], whole[-3:]
        parts = []
        while len(h) > 2:
            parts.insert(0, h[-2:]); h = h[:-2]
        if h: parts.insert(0, h)
        whole = ",".join(parts) + "," + t
    return f"{whole}.{dec}"


def generate(out_dir, seed=7, n_loans=2500, end_date=date(2026, 11, 26), plant=True, raw=False):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    start = end_date - timedelta(days=89)
    days = [start + timedelta(d) for d in range(90) if (start + timedelta(d)).weekday() < 6]
    used_acct, used_utr = set(), set()
    loans, payouts, debits, truth = [], [], [], []
    ctr = {"loan": 0, "payout": 0}

    def acct():
        while True:
            a = str(rng.randint(10**11, 10**12 - 1))
            if a not in used_acct:
                used_acct.add(a); return a

    def ifsc():
        return rng.choice(BANKS) + "0" + str(rng.randint(0, 999999)).zfill(6)

    def utr(neft=False):
        while True:
            u = ("HDFCN52026" + str(rng.randint(10**8, 10**9 - 1))) if neft else str(rng.randint(10**11, 10**12 - 1))
            if u not in used_utr:
                used_utr.add(u); return u

    def name():
        n = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        return n if rng.random() < 0.8 else f"{n} {rng.choice(LAST)}"

    def when(day=None, minute=None):
        d = day or rng.choice(days)
        m = minute if minute is not None else rng.randint(9 * 60 + 30, 17 * 60 + 30)
        return datetime(d.year, d.month, d.day) + timedelta(minutes=m)

    def loan(sanctioned=None, borrower=None, acct_=None, ifsc_=None):
        ctr["loan"] += 1
        lid = f"LN-{55000 + ctr['loan']}"
        sanc = sanctioned or rng.choice(SANCTIONS)
        l = dict(loan_id=lid, name=borrower or name(), acct=acct_ or acct(), ifsc=ifsc_ or ifsc(), sanctioned=sanc,
                 sanction_date=(start - timedelta(days=rng.randint(1, 20))))
        loans.append(l)
        return l

    def payout(l, amount=None, dt=None, p_acct=None, p_ifsc=None, p_name=None, status="APPROVED", debit=True, lag=0,
               debit_amount=None, neft=None, loan_id=None):
        ctr["payout"] += 1
        pid = f"P-{90000 + ctr['payout']}"
        neft = (rng.random() < 0.25) if neft is None else neft
        u = utr(neft)
        dt = dt or when()
        amt = amount if amount is not None else l["sanctioned"]
        p = dict(payout_id=pid, loan_id=loan_id if loan_id is not None else l["loan_id"], amount=amt, dt=dt,
                 acct=p_acct or l["acct"], ifsc=p_ifsc or l["ifsc"], name=p_name if p_name is not None else l["name"].upper(),
                 status=status, approved_by=rng.choice(APPROVERS) if status == "APPROVED" else "", utr=u)
        payouts.append(p)
        if debit:
            bd = min(dt.date() + timedelta(days=lag if lag else (rng.randint(0, 1) if neft else 0)), end_date)
            add_debit(bd, amt if debit_amount is None else debit_amount, u, p["name"], p["acct"], p["ifsc"], p["loan_id"], neft)
        return p

    def add_debit(d, amt, u, nm, ac, ifs, lid, neft):
        narr = (f"NEFT DR-{ifs}-{nm}-{u}-{lid}" if neft else f"IMPS-{u}-{nm}-{ifs[:4]}-XXXXXXXX{ac[-4:]}-{lid}")
        debits.append(dict(date=d, narration=narr[:90], amount=amt, utr=u))

    def case(code, p, expected=None, **kw):
        truth.append(dict(case=code, payout_id=p["payout_id"], utr=p["utr"], expected=expected or [code], **kw))

    # ---- legitimate book
    for _ in range(n_loans):
        payout(loan())

    def _plant():
        mid = days[8:-16]
        # ---- planted: account mismatch (3 with other name returned, 2 with borrower name returned)
        for i in range(5):
            l = loan()
            p = payout(l, dt=when(rng.choice(mid)), p_acct=acct(), p_ifsc=ifsc(),
                       p_name=(name().upper() if i < 3 else l["name"].upper()))
            case("ACCT_MISMATCH", p)
        # ---- mule account serving 4 borrowers
        mule, mule_ifsc = acct(), ifsc()
        for _ in range(4):
            l = loan()
            p = payout(l, dt=when(rng.choice(mid)), p_acct=mule, p_ifsc=mule_ifsc, p_name="DHANALAKSHMI ENTERPRISES")
            case("SHARED_ACCT", p, ["SHARED_ACCT", "ACCT_MISMATCH"])
        # ---- joint account decoy (genuine family account): flagged for review, expected to be marked Legit
        joint, joint_ifsc = acct(), ifsc()
        for nm in ("Ramesh Naidu", "Sunitha Naidu"):
            l = loan(borrower=nm, acct_=joint, ifsc_=joint_ifsc)
            p = payout(l, dt=when(rng.choice(mid)), p_name="RAMESH NAIDU / SUNITHA NAIDU")
            truth.append(dict(case="JOINT_ACCOUNT_DECOY", payout_id=p["payout_id"], utr=p["utr"], expected=["SHARED_ACCT"], reviewer="Legit"))
        # ---- over sanction, cumulative over sanction, no loan record
        for _ in range(4):
            l = loan(); p = payout(l, amount=int(l["sanctioned"] * 1.3), dt=when(rng.choice(mid))); case("OVER_SANCTION", p)
        for _ in range(2):
            l = loan(sanctioned=150000); d = rng.choice(mid)
            payout(l, amount=100000, dt=when(d))
            p = payout(l, amount=90000, dt=when(d + timedelta(days=10)))
            case("CUM_OVER_SANCTION", p)
        for _ in range(3):
            l = loan(); p = payout(l, loan_id=f"LN-9{rng.randint(1000, 9999)}", dt=when(rng.choice(mid))); case("NO_LOAN_RECORD", p)
        # ---- duplicates (both legs are approved and debited)
        for _ in range(4):
            l = loan(); d = rng.choice(mid)
            payout(l, dt=when(d))
            p = payout(l, dt=when(d + timedelta(days=rng.randint(1, 2))))
            case("DUPLICATE", p)
        # ---- name mismatch (account is the KYC account, bank returns a different holder)
        for _ in range(3):
            l = loan(); p = payout(l, dt=when(rng.choice(mid)), p_name=name().upper() + " TRADERS"); case("NAME_MISMATCH", p)
        # ---- name variants that must NOT be flagged
        for base, ret in [("Ravi Kumar Kotha", "K RAVI KUMAR"), ("Mohammad Rafi", "MD RAFI"), ("Lakshmi Devi", "LAXMI DEVI"),
                          ("Venkata Srinivas Reddy", "SRINIVAS REDDY VENKAT"), ("Shaik Abdul Khader", "SK ABDUL KADER"),
                          ("Smt. Padmavathi", "PADMAVATHI W/O RAMESH")]:
            l = loan(borrower=base); p = payout(l, dt=when(rng.choice(mid)), p_name=ret)
            truth.append(dict(case="NAME_VARIANT_DECOY", payout_id=p["payout_id"], utr=p["utr"], must_not=["NAME_MISMATCH"]))
        # ---- per-account velocity: 5 tranches on one loan inside 25 minutes
        l = loan(sanctioned=275000); d = rng.choice(mid)
        for k, amt in enumerate([40000, 45000, 50000, 55000, 60000]):
            p = payout(l, amount=amt, dt=when(d, 14 * 60 + 5 * k)); case("VELOCITY_ACCT", p)
        # ---- book-wide burst: 30 payouts in one hour
        bd = rng.choice(mid)
        for k in range(30):
            p = payout(loan(), dt=when(bd, 11 * 60 + rng.randint(0, 59))); case("VELOCITY_BOOK", p)
        # ---- off-hours
        for mins in (115, 23 * 60 + 10, 160):
            l = loan(); p = payout(l, dt=when(rng.choice(mid), mins)); case("OFF_HOURS", p)
        # ---- high value to a first-time payee
        for amt in (450000, 400000):
            l = loan(sanctioned=500000); p = payout(l, amount=amt, dt=when(rng.choice(mid))); case("HV_NEW_PAYEE", p)
        # ---- approved but never debited
        for _ in range(3):
            l = loan(); p = payout(l, dt=when(rng.choice(mid)), debit=False); case("UNMATCHED_PAYOUT", p)
        # ---- amount and date mismatches between payout and bank debit
        for extra in (10000, 25000):
            l = loan(); p = payout(l, dt=when(rng.choice(mid)), debit_amount=l["sanctioned"] + extra); case("AMOUNT_MISMATCH", p)
        for _ in range(2):
            l = loan(); p = payout(l, dt=when(rng.choice(days[5:-14])), lag=9, neft=True); case("DATE_MISMATCH", p)
        # ---- bank debits with no approved payout (bypass signature)
        for amt in (480000, 128500, 291750, 96400, 355200):
            u = utr(); d = rng.choice(mid)
            add_debit(d, amt, u, name().upper(), acct(), ifsc(), "", False)
            truth.append(dict(case="UNAPPROVED_DEBIT", payout_id=None, utr=u, item_type="debit", expected=["UNAPPROVED_DEBIT"]))
        # ---- debit that matches a payout still in PENDING
        l = loan(); p = payout(l, dt=when(rng.choice(mid)), status="PENDING")
        truth.append(dict(case="UNAPPROVED_DEBIT", payout_id=p["payout_id"], utr=p["utr"], item_type="debit", expected=["UNAPPROVED_DEBIT"]))

    if plant:
        _plant()
    if raw:
        return dict(loans=loans, payouts=payouts, debits=debits, truth=truth, start=start, end=end_date, rng=rng)

    # ---------------------------------------------------------------- write files
    rng.shuffle(loans)
    with open(out / "sanction_master.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Loan Account No", "Customer Name", "KYC Bank A/c", "KYC IFSC", "Sanctioned Amount (Rs)", "Sanction Date"])
        for l in loans:
            w.writerow([l["loan_id"], l["name"], l["acct"], l["ifsc"], _inr2(l["sanctioned"]), l["sanction_date"].strftime("%d-%m-%Y")])

    from openpyxl import Workbook
    wb = Workbook(); ws = wb.active; ws.title = "Payouts"
    ws.append(["Payout Ref", "Loan No", "Disbursed Amount", "Payout Date Time", "Beneficiary A/c No", "Beneficiary IFSC",
               "Name as per Bank", "Approval Status", "Approved By", "UTR No"])
    for p in sorted(payouts, key=lambda x: x["dt"]):
        ws.append([p["payout_id"], p["loan_id"], p["amount"], p["dt"], p["acct"], p["ifsc"], p["name"], p["status"],
                   p["approved_by"], p["utr"]])
        ws.cell(ws.max_row, 5).number_format = "@"
    wb.save(out / "payout_register.xlsx")

    rows = []
    for d in debits:
        rows.append((d["date"], d["narration"], d["utr"], d["amount"], 0.0))
    d = start
    while d <= end_date:                                  # recurring bank charges and funding credits
        if d.day == 1:
            rows += [(d, "SMS ALERT CHARGES", "", 590.0, 0.0), (d, "GST ON BANK CHARGES", "", 106.2, 0.0),
                     (d, "ACCOUNT MAINTENANCE CHARGES", "", 1180.0, 0.0)]
        if d.weekday() == 0:
            rows.append((d, "NEFT CR-HDFC0000001-HEAD OFFICE FUNDING", "N" + str(rng.randint(10**9, 10**10)), 0.0, 5_000_000.0))
        d += timedelta(days=1)
    rows.sort(key=lambda r: (r[0], r[1]))
    bal = 150_000_000.0
    with open(out / "bank_statement_hdfc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["HDFC BANK LTD."]); w.writerow(["Account Branch : KADAPA"])
        w.writerow([f"Statement From : {start:%d/%m/%Y} To: {end_date:%d/%m/%Y}"]); w.writerow([])
        w.writerow(["Date", "Narration", "Chq./Ref.No.", "Value Dt", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"])
        for dt_, narr, ref, wd, dp in rows:
            bal += dp - wd
            w.writerow([dt_.strftime("%d/%m/%y"), narr, ref, dt_.strftime("%d/%m/%y"), _inr2(wd) if wd else "", _inr2(dp) if dp else "", _inr2(bal)])
        w.writerow([]); w.writerow(["STATEMENT SUMMARY"]); w.writerow(["This is a computer generated statement and does not require a signature."])

    gt = dict(seed=seed, n_loans=n_loans, n_payouts=len(payouts), n_debits=len(debits), cases=truth)
    (out / "ground_truth.json").write_text(json.dumps(gt, indent=2), encoding="utf-8")
    return gt
