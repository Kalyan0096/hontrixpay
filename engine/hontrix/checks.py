"""Detection checks V0.6 - V0.13. Every finding carries the source rows that produced it."""
from __future__ import annotations

import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

from .config import CHECKS
from .normalise import mask_acct, name_score, norm_name_key


@dataclass
class Finding:
    item_id: str
    item_type: str            # "payout" or "debit"
    code: str
    weight: float
    detail: str
    amount: float
    evidence: dict = field(default_factory=dict)
    src: list = field(default_factory=list)
    loan_id: str = ""
    dt: object = None
    payee: str = ""


def inr(x) -> str:
    n = int(round(abs(x)))
    s = str(n)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if x < 0 else "") + s


def _psrc(p):
    return f"{p['_file']} r{p['_row']}"


def run_checks(ctx):
    cfg, W = ctx.cfg, ctx.cfg.weights
    pay, deb, sanc, rec = ctx.payouts, ctx.debits, ctx.sanction, ctx.recon
    F, seen = [], set()

    def add_payout(p, code, detail, evidence=None, weight=None, extra_src=()):
        if (p["payout_id"], code) in seen:
            return
        seen.add((p["payout_id"], code))
        F.append(Finding(p["payout_id"], "payout", code, W[code] if weight is None else weight, detail, p["amount"],
                         evidence or {}, [_psrc(p)] + list(extra_src), p["loan_id"], p["dt"], mask_acct(p["acct"])))

    # ---- V0.6 payee account vs KYC, V0.7 name match, V0.8 sanction validation
    for p in pay:
        s = sanc.get(p["loan_id"])
        if s is None:
            add_payout(p, "NO_LOAN_RECORD",
                       f"Loan '{p['loan_id'] or '(blank)'}' not found in the sanction master.",
                       {"loan_id": p["loan_id"]})
            continue
        ssrc = [f"{s['_file']} r{s['_row']}"]
        acct_diff, ifsc_diff = p["acct_key"] != s["acct_key"], p["ifsc"] != s["ifsc"]
        if acct_diff or ifsc_diff:
            bits = []
            if acct_diff:
                bits.append(f"account {mask_acct(p['acct'])} vs KYC {mask_acct(s['acct'])}")
            if ifsc_diff:
                bits.append(f"IFSC {p['ifsc'] or '(blank)'} vs KYC {s['ifsc'] or '(blank)'}")
            add_payout(p, "ACCT_MISMATCH" if acct_diff else "IFSC_MISMATCH", "Payee differs from KYC: " + "; ".join(bits),
                       {"payee_account": mask_acct(p["acct"]), "kyc_account": mask_acct(s["acct"]),
                        "payee_ifsc": p["ifsc"], "kyc_ifsc": s["ifsc"]}, extra_src=ssrc)
        if p["name"]:
            sc = name_score(s["name"], p["name"])
            if sc < cfg.name_match_threshold:
                w = min(60.0, W["NAME_MISMATCH"] + (cfg.name_match_threshold - sc) * 0.3)
                add_payout(p, "NAME_MISMATCH",
                           f"Borrower '{s['name']}' vs bank-returned '{p['name']}' (match score {sc:.0f}/100).",
                           {"borrower_name": s["name"], "bank_returned_name": p["name"], "match_score": sc},
                           weight=w, extra_src=ssrc)
        if p["amount"] > s["sanctioned"] + cfg.amount_tolerance:
            add_payout(p, "OVER_SANCTION",
                       f"Payout Rs {inr(p['amount'])} exceeds sanction Rs {inr(s['sanctioned'])}.",
                       {"sanctioned_amount": s["sanctioned"], "excess": p["amount"] - s["sanctioned"]}, extra_src=ssrc)

    by_loan = defaultdict(list)
    for p in pay:
        by_loan[p["loan_id"]].append(p)
    for lid, pl in by_loan.items():
        s = sanc.get(lid)
        if not s:
            continue
        cum = 0.0
        for p in sorted(pl, key=lambda x: x["dt"]):
            cum += p["amount"]
            if cum > s["sanctioned"] + cfg.amount_tolerance and p["amount"] <= s["sanctioned"] + cfg.amount_tolerance:
                add_payout(p, "CUM_OVER_SANCTION",
                           f"Cumulative payouts on loan reach Rs {inr(cum)} against sanction Rs {inr(s['sanctioned'])}.",
                           {"cumulative": cum, "sanctioned_amount": s["sanctioned"]},
                           extra_src=[f"{s['_file']} r{s['_row']}"])

    # ---- V0.9 duplicates
    groups = defaultdict(list)
    for p in pay:
        groups[(p["loan_id"], round(p["amount"]))].append(p)
    for g in groups.values():
        for i in range(1, len(g)):
            gap = (g[i]["dt"] - g[i - 1]["dt"]).total_seconds() / 86400
            if gap <= cfg.duplicate_window_days:
                add_payout(g[i], "DUPLICATE",
                           f"Same loan and amount as {g[i-1]['payout_id']} ({gap:.1f} days earlier).",
                           {"original_payout": g[i - 1]["payout_id"], "days_apart": round(gap, 2)}, extra_src=[_psrc(g[i - 1])])
    agroups = defaultdict(list)
    for p in pay:
        if p["acct_key"]:
            agroups[(p["acct_key"], round(p["amount"]))].append(p)
    for g in agroups.values():
        for i in range(1, len(g)):
            for j in range(i):
                gap = (g[i]["dt"] - g[j]["dt"]).total_seconds() / 86400
                if g[i]["loan_id"] != g[j]["loan_id"] and gap <= cfg.duplicate_account_window_days:
                    add_payout(g[i], "DUPLICATE",
                               f"Same account and amount as {g[j]['payout_id']} on a different loan ({gap:.1f} days earlier).",
                               {"original_payout": g[j]["payout_id"], "days_apart": round(gap, 2)}, extra_src=[_psrc(g[j])])
                    break

    # ---- V0.10 shared payee account
    by_acct = defaultdict(list)
    for p in pay:
        if p["acct_key"]:
            by_acct[p["acct_key"]].append(p)
    for k, pl in by_acct.items():
        loans = {p["loan_id"] for p in pl}
        if len(loans) < 2:
            continue
        borrowers = set()
        for p in pl:
            s = sanc.get(p["loan_id"])
            borrowers.add(norm_name_key(s["name"]) if s else (norm_name_key(p["name"]) or p["loan_id"]))
        if len(borrowers) >= cfg.shared_account_min_borrowers:
            for p in pl:
                add_payout(p, "SHARED_ACCT",
                           f"Account {mask_acct(p['acct'])} received payouts for {len(loans)} loans / {len(borrowers)} borrowers.",
                           {"loans_on_account": ", ".join(sorted(loans)), "borrowers": len(borrowers)},
                           extra_src=[_psrc(q) for q in pl if q is not p][:3])

    # ---- V0.11 velocity and timing
    if ctx.has_time:
        for k, pl in by_acct.items():
            if len(pl) < cfg.account_burst_count:
                continue
            pl = sorted(pl, key=lambda x: x["dt"])
            j, hit = 0, set()
            for i in range(len(pl)):
                while (pl[i]["dt"] - pl[j]["dt"]).total_seconds() > cfg.account_burst_minutes * 60:
                    j += 1
                if i - j + 1 >= cfg.account_burst_count:
                    hit.update(range(j, i + 1))
            for i in sorted(hit):
                add_payout(pl[i], "VELOCITY_ACCT",
                           f"{len(hit)} payouts to account {mask_acct(pl[i]['acct'])} within {cfg.account_burst_minutes} minutes.",
                           {"payouts_in_burst": len(hit)})
        buckets = defaultdict(list)
        for p in pay:
            buckets[p["dt"].replace(minute=0, second=0, microsecond=0)].append(p)
        if len(buckets) >= 3:
            counts = [len(v) for v in buckets.values()]
            thr = max(cfg.book_burst_min_count, statistics.mean(counts) + cfg.book_burst_sigma * statistics.pstdev(counts))
            for hour, pl in buckets.items():
                if len(pl) >= thr:
                    for p in pl:
                        add_payout(p, "VELOCITY_BOOK",
                                   f"{len(pl)} payouts in the hour starting {hour:%d-%b %H:%M} (alert level {thr:.0f}).",
                                   {"payouts_in_hour": len(pl)})
        for p in pay:
            h = p["dt"].hour
            if h >= cfg.off_hours_start or h < cfg.off_hours_end:
                add_payout(p, "OFF_HOURS", f"Payout made at {p['dt']:%H:%M}, outside normal hours.", {"time": f"{p['dt']:%H:%M}"})
    first = {}
    for p in pay:                                         # pay is sorted by time
        if p["acct_key"] and p["acct_key"] not in first:
            first[p["acct_key"]] = p
    for p in first.values():
        if p["amount"] >= cfg.high_value_new_payee:
            add_payout(p, "HV_NEW_PAYEE", f"Rs {inr(p['amount'])} to an account first seen in this period.", {})

    # ---- V0.12 reverse reconciliation: every bank debit needs an approved payout
    for ti, t in enumerate(deb):
        if t["ignored"]:
            continue
        pi = rec["debit_match"].get(ti)
        why = None
        if pi is None:
            why = "no payout record matches this debit"
            if ti in rec["dup_debit"]:
                why = f"second debit carrying the reference of payout {rec['dup_debit'][ti]} (possible double debit)"
        elif not pay[pi]["approved"]:
            why = f"matched to payout {pay[pi]['payout_id']} whose status is '{pay[pi]['status'] or 'not approved'}'"
        if why:
            F.append(Finding(t["txn_id"], "debit", "UNAPPROVED_DEBIT", W["UNAPPROVED_DEBIT"],
                             f"Bank debit Rs {inr(t['amount'])} on {t['dt']:%d-%b-%Y}: {why}.", t["amount"],
                             {"narration": t["narration"][:120], "bank_date": f"{t['dt']:%d-%b-%Y}"},
                             [f"{t['_file']} r{t['_row']}"] + ([_psrc(pay[pi])] if pi is not None else []),
                             pay[pi]["loan_id"] if pi is not None else "", t["dt"], ""))

    # ---- V0.13 forward reconciliation
    smin, smax = ctx.bank_info["stmt_min"], ctx.bank_info["stmt_max"]
    ctx.out_of_window = 0
    for pi, p in enumerate(pay):
        if not p["approved"]:
            continue
        m = rec["payout_match"].get(pi)
        if m is None:
            if smin and smax and smin - timedelta(days=1) <= p["dt"] <= smax - timedelta(days=cfg.unmatched_payout_grace_days):
                add_payout(p, "UNMATCHED_PAYOUT", "Approved payout with no matching bank debit in the statement.", {})
            else:
                ctx.out_of_window += 1
            continue
        ti, method = m
        t = deb[ti]
        tsrc = [f"{t['_file']} r{t['_row']}"]
        if method == "UTR" and abs(t["amount"] - p["amount"]) > cfg.amount_tolerance:
            add_payout(p, "AMOUNT_MISMATCH",
                       f"Payout Rs {inr(p['amount'])} but bank debited Rs {inr(t['amount'])} (difference Rs {inr(t['amount'] - p['amount'])}).",
                       {"payout_amount": p["amount"], "debit_amount": t["amount"]}, extra_src=tsrc)
        dd = abs((t["dt"].date() - p["dt"].date()).days)
        if dd > cfg.recon_date_window_days:
            add_payout(p, "DATE_MISMATCH", f"Bank debit dated {dd} days from the payout date.",
                       {"payout_date": f"{p['dt']:%d-%b-%Y}", "debit_date": f"{t['dt']:%d-%b-%Y}"}, extra_src=tsrc)
    return F
