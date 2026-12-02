"""Acceptance gate for V0 build: the synthetic run must find every planted case (blueprint section 8)."""
from __future__ import annotations

import json
import tempfile
from collections import defaultdict
from pathlib import Path

from .gapcheck import run_gap_check
from .synth import generate


def evaluate(result, truth_cases):
    by_payout = defaultdict(set)
    debit_codes = []                                      # (item, codes)
    for it in result["items"]:
        if it.item_type == "payout":
            by_payout[it.item_id].update(it.codes)
        else:
            debit_codes.append(it)
    missed, bad_decoys, found = [], [], 0
    planted_payouts = set()
    for c in truth_cases:
        if c.get("payout_id"):
            planted_payouts.add(c["payout_id"])
        if c.get("item_type") == "debit":
            hit = [d for d in debit_codes if c["utr"] in " ".join(f.evidence.get("narration", "") for f in d.findings)
                   or any(c["utr"] in f.detail for f in d.findings)]
            if hit and "UNAPPROVED_DEBIT" in hit[0].codes:
                found += 1
            else:
                missed.append(c)
            continue
        if "expected" in c:
            got = by_payout.get(c["payout_id"], set())
            if set(c["expected"]) <= got:
                found += 1
            else:
                missed.append(dict(c, got=sorted(got)))
        if "must_not" in c:
            got = by_payout.get(c["payout_id"], set())
            if set(c["must_not"]) & got:
                bad_decoys.append(dict(c, got=sorted(got)))
    expected_total = sum(1 for c in truth_cases if "expected" in c)
    stray = [it for it in result["items"] if it.needs_review and it.item_type == "payout" and it.item_id not in planted_payouts]
    stray_debits = [it for it in result["items"] if it.needs_review and it.item_type == "debit"
                    and not any(c.get("item_type") == "debit" and (c["utr"] in " ".join(f.evidence.get("narration", "") + f.detail for f in it.findings)) for c in truth_cases)]
    return dict(expected=expected_total, found=found, missed=missed, bad_decoys=bad_decoys,
                stray_flagged=[(i.item_id, i.band, i.codes) for i in stray + stray_debits])


def main(keep=None, log=print):
    d = Path(keep) if keep else Path(tempfile.mkdtemp(prefix="hontrix_selftest_"))
    gt = generate(d / "data")
    res = run_gap_check("Sample NBFC", d / "data" / "sanction_master.csv", d / "data" / "payout_register.xlsx",
                        d / "data" / "bank_statement_hdfc.csv", d / "out", bank_template="hdfc", templates_dir=d / "templates", log=lambda *_: None)
    ev = evaluate(res, gt["cases"])
    log(f"Run {res['run_id']}: {res['n_payouts']} payouts, {res['n_debits']} debits, {res['n_flagged']} flagged for review")
    log(f"Planted cases found: {ev['found']}/{ev['expected']}")
    log(f"Decoys wrongly flagged: {len(ev['bad_decoys'])}")
    log(f"Unplanted items flagged for review (false positives): {len(ev['stray_flagged'])}")
    for s in ev["stray_flagged"][:10]:
        log("   ", s)
    for m in ev["missed"]:
        log("  MISSED:", json.dumps(m, default=str))
    ok = not ev["missed"] and not ev["bad_decoys"] and not ev["stray_flagged"]
    log("PASS" if ok else "FAIL")
    log(f"Outputs: {d / 'out'}")
    return 0 if ok else 1
