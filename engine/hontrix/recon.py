"""One-to-one matching of payouts and bank debits (V0.12 / V0.13)."""
from __future__ import annotations

from collections import defaultdict


def reconcile(payouts, debits, cfg):
    tok_idx = defaultdict(list)
    for ti, t in enumerate(debits):
        if not t["ignored"]:
            for tk in t["tokens"]:
                tok_idx[tk].append(ti)
    payout_match, debit_match, dup_debit = {}, {}, {}

    # pass 1: UTR
    for pi, p in enumerate(payouts):
        if not p["utr"]:
            continue
        free = [ti for ti in tok_idx.get(p["utr"], []) if ti not in debit_match]
        if free:
            ti = min(free, key=lambda i: abs(debits[i]["amount"] - p["amount"]))
            payout_match[pi] = (ti, "UTR")
            debit_match[ti] = pi
    for pi, (ti, _) in payout_match.items():             # a second debit carrying a matched payout's UTR
        for tj in tok_idx.get(payouts[pi]["utr"], []):
            if tj != ti and tj not in debit_match:
                dup_debit[tj] = payouts[pi]["payout_id"]

    # pass 2: amount + date window (+ account hint) for what is left
    by_amt = defaultdict(list)
    for pi, p in enumerate(payouts):
        if pi not in payout_match:
            by_amt[round(p["amount"])].append(pi)
    tol, win = cfg.amount_tolerance, cfg.recon_date_window_days
    for ti, t in enumerate(debits):
        if t["ignored"] or ti in debit_match or ti in dup_debit:
            continue
        r, best = round(t["amount"]), None
        for k in (r - 1, r, r + 1):
            for pi in by_amt.get(k, []):
                if pi in payout_match:
                    continue
                p = payouts[pi]
                if abs(p["amount"] - t["amount"]) > tol:
                    continue
                dd = abs((t["dt"].date() - p["dt"].date()).days)
                if dd > win:
                    continue
                hint = bool(p["acct"]) and p["acct"][-4:] in t["narration"]
                key = (0 if hint else 1, dd)
                if best is None or key < best[0]:
                    best = (key, pi, hint)
        if best:
            _, pi, hint = best
            payout_match[pi] = (ti, "AMOUNT+DATE+ACCT" if hint else "AMOUNT+DATE")
            debit_match[ti] = pi
    return dict(payout_match=payout_match, debit_match=debit_match, dup_debit=dup_debit)
