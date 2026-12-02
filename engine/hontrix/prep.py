"""Data quality gate (V0.4) and typing/normalisation of the three inputs (V0.5)."""
from __future__ import annotations

import re
from datetime import datetime, time

from .normalise import (acct_key, clean_account, clean_ifsc, parse_amount, parse_datetime, valid_account, valid_ifsc)


class Issues:
    def __init__(self):
        self.d = {}

    def add(self, table, field, issue, row=None, quarantined=False):
        e = self.d.setdefault((table, field, issue), dict(table=table, field=field, issue=issue, count=0, rows=[], quarantined=quarantined))
        e["count"] += 1
        if row is not None and len(e["rows"]) < 8:
            e["rows"].append(row)

    def list(self):
        return sorted(self.d.values(), key=lambda e: (e["table"], not e["quarantined"], e["field"]))


def prep_sanction(tbl, issues):
    out = {}
    for r in tbl.records:
        lid = r["loan_id"].strip()
        if not lid:
            issues.add("sanction", "loan_id", "missing loan id - row excluded", r["_row"], True)
            continue
        amt = parse_amount(r["sanctioned_amount"])
        if amt is None or amt <= 0:
            issues.add("sanction", "sanctioned_amount", "missing, zero or unreadable amount - row excluded", r["_row"], True)
            continue
        acct, ifsc = clean_account(r["kyc_account"]), clean_ifsc(r["kyc_ifsc"])
        if not acct:
            issues.add("sanction", "kyc_account", "missing KYC account", r["_row"])
        elif not valid_account(acct):
            issues.add("sanction", "kyc_account", "account number not 9-18 digits", r["_row"])
        if ifsc and not valid_ifsc(ifsc):
            issues.add("sanction", "kyc_ifsc", "IFSC format invalid", r["_row"])
        if not r["borrower_name"].strip():
            issues.add("sanction", "borrower_name", "missing borrower name", r["_row"])
        if lid in out:
            issues.add("sanction", "loan_id", "duplicate loan id - first row kept", r["_row"])
            continue
        out[lid] = dict(loan_id=lid, name=r["borrower_name"].strip(), acct=acct, acct_key=acct_key(acct), ifsc=ifsc,
                        sanctioned=amt, _row=r["_row"], _file=tbl.file)
    return out


def prep_payouts(tbl, issues, cfg):
    out, seen = [], {}
    has_status = "approval_status" in tbl.mapping
    has_by = "approved_by" in tbl.mapping
    if not (has_status or has_by):
        issues.add("payout", "approval", "no approval column supplied - every payout treated as approved; "
                   "reverse reconciliation can only find debits with no payout record")
    approved_set = {s.upper() for s in cfg.approved_statuses}
    for r in tbl.records:
        pid = r["payout_id"].strip()
        if not pid:
            issues.add("payout", "payout_id", "missing payout id - row excluded", r["_row"], True)
            continue
        amt = parse_amount(r["amount"])
        if amt is None or amt <= 0:
            issues.add("payout", "amount", "missing, zero or unreadable amount - row excluded", r["_row"], True)
            continue
        dt = parse_datetime(r["payout_dt"])
        if dt is None:
            issues.add("payout", "payout_dt", "missing or unreadable date - row excluded", r["_row"], True)
            continue
        lid = r["loan_id"].strip()
        if not lid:
            issues.add("payout", "loan_id", "missing loan id (treated as no loan record)", r["_row"])
        acct, ifsc = clean_account(r["payee_account"]), clean_ifsc(r["payee_ifsc"])
        if not acct:
            issues.add("payout", "payee_account", "missing payee account", r["_row"])
        elif not valid_account(acct):
            issues.add("payout", "payee_account", "account number not 9-18 digits", r["_row"])
        if ifsc and not valid_ifsc(ifsc):
            issues.add("payout", "payee_ifsc", "IFSC format invalid", r["_row"])
        name = r.get("payee_name", "").strip()
        if "payee_name" not in tbl.mapping:
            pass
        elif not name:
            issues.add("payout", "payee_name", "no bank-returned name - name check skipped for row", r["_row"])
        status = r.get("approval_status", "").strip().upper()
        by = r.get("approved_by", "").strip()
        if has_status:
            approved = status in approved_set
        elif has_by:
            approved = bool(by)
        else:
            approved = True
        utr = re.sub(r"[\s\-]", "", r.get("utr", "")).upper()
        if pid in seen:
            issues.add("payout", "payout_id", "duplicate payout id - first row kept", r["_row"])
            continue
        p = dict(payout_id=pid, loan_id=lid, amount=amt, dt=dt, acct=acct, acct_key=acct_key(acct), ifsc=ifsc, name=name,
                 status=status, approved_by=by, approved=approved, utr=utr, _row=r["_row"], _file=tbl.file)
        seen[pid] = p
        out.append(p)
    has_time = any(p["dt"].time() != time(0, 0) for p in out)
    if out and not has_time:
        issues.add("payout", "payout_dt", "no time-of-day in payout dates - burst and off-hours checks skipped")
    out.sort(key=lambda p: p["dt"])
    return out, has_time


_TOKEN = re.compile(r"[A-Z0-9]{12,24}")


def utr_tokens(text: str) -> set:
    return {t for t in _TOKEN.findall(str(text).upper()) if sum(c.isdigit() for c in t) >= 8}


def prep_bank(tbl, issues, cfg):
    debits, dates = [], []
    info = dict(n_credits=0, credit_total=0.0, n_nontxn=0, n_ignored=0, ignored_total=0.0)
    pat = re.compile("|".join(re.escape(p) for p in cfg.ignore_debit_patterns), re.I) if cfg.ignore_debit_patterns else None
    for r in tbl.records:
        dt = parse_datetime(r["txn_date"])
        deb = parse_amount(r["debit"])
        cr = parse_amount(r.get("credit", ""))
        if dt is None:
            if not deb and not cr:                      # preamble / footer / summary lines
                info["n_nontxn"] += 1
            else:
                issues.add("bank", "txn_date", "unreadable date on a row with an amount - row excluded", r["_row"], True)
            continue
        dates.append(dt)
        if deb is None or deb <= 0:
            if cr and cr > 0:
                info["n_credits"] += 1
                info["credit_total"] += cr
            continue
        narr = r["narration"]
        toks = utr_tokens(narr) | utr_tokens(r.get("ref", ""))
        ignored = bool(pat and pat.search(narr) and deb <= cfg.ignore_debit_max_amount)
        if ignored:
            info["n_ignored"] += 1
            info["ignored_total"] += deb
        debits.append(dict(txn_id=r.get("txn_id", "").strip() or f"TXN-{r['_row']}", dt=dt, narration=narr, amount=deb,
                           tokens=toks, ignored=ignored, _row=r["_row"], _file=tbl.file))
    info["stmt_min"] = min(dates) if dates else None
    info["stmt_max"] = max(dates) if dates else None
    if not debits:
        issues.add("bank", "debit", "no debit rows found in the bank statement")
    debits.sort(key=lambda t: t["dt"])
    return debits, info
