"""Orchestrator: three files in, findings + PDF + XLSX out. Everything runs locally."""
from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from . import __version__
from .checks import run_checks
from .config import CHECKS, REVIEW_BANDS, load_config
from .io_tables import load_table, load_template, save_template, template_path
from .prep import Issues, prep_bank, prep_payouts, prep_sanction
from .recon import reconcile
from .scoring import score_items


class Ctx:
    pass


def run_gap_check(client, sanction, payouts, bank, out_dir, bank_template="generic", config_path=None,
                  templates_dir="templates", reports=True, log=print):
    cfg = load_config(config_path)
    saved = load_template(templates_dir, client)
    log("1/6 Reading files (local only) ...")
    t_s = load_table(sanction, "sanction", saved.get("sanction"))
    t_p = load_table(payouts, "payout", saved.get("payout"))
    t_b = load_table(bank, "bank", saved.get("bank"), bank=bank_template)
    tpath = save_template(templates_dir, client, [t_s, t_p, t_b])

    log("2/6 Data quality gate and normalisation ...")
    issues = Issues()
    ctx = Ctx()
    ctx.cfg = cfg
    ctx.sanction = prep_sanction(t_s, issues)
    ctx.payouts, ctx.has_time = prep_payouts(t_p, issues, cfg)
    ctx.debits, ctx.bank_info = prep_bank(t_b, issues, cfg)
    if not ctx.payouts:
        raise ValueError("No usable payout rows after the data quality gate - see the data quality notes.")

    log("3/6 Reconciling payouts and bank debits ...")
    ctx.recon = reconcile(ctx.payouts, ctx.debits, cfg)

    log("4/6 Running checks ...")
    findings = run_checks(ctx)

    log("5/6 Scoring ...")
    items = score_items(findings, cfg)

    hashes = {t.entity: t.sha256 for t in (t_s, t_p, t_b)}
    cfg_json = json.dumps(cfg.to_dict(), sort_keys=True, default=list)
    run_id = "GC-" + hashlib.sha256(("|".join(hashes[k] for k in sorted(hashes)) + cfg_json + __version__).encode()).hexdigest()[:8].upper()

    by_code = defaultdict(lambda: dict(count=0, exposure=0.0))
    for it in items:
        if not it.needs_review:
            continue
        for c in set(it.codes):
            by_code[c]["count"] += 1
            by_code[c]["exposure"] += it.amount
    review = [i for i in items if i.needs_review]
    pdts = [p["dt"] for p in ctx.payouts]
    result = dict(
        client=client, run_id=run_id, version=__version__, generated=datetime.now(), cfg=cfg, items=items, findings=findings,
        issues=issues.list(), tables=[t_s, t_p, t_b], hashes=hashes, template_path=str(tpath),
        n_payouts=len(ctx.payouts), n_debits=len([d for d in ctx.debits if not d["ignored"]]), n_loans=len(ctx.sanction),
        period_start=min(pdts), period_end=max(pdts), stmt_min=ctx.bank_info["stmt_min"], stmt_max=ctx.bank_info["stmt_max"],
        bank_info=ctx.bank_info, has_time=ctx.has_time, out_of_window=ctx.out_of_window,
        n_flagged=len(review), exposure=sum(i.amount for i in review),
        n_unapproved=sum(1 for i in review if "UNAPPROVED_DEBIT" in i.codes),
        n_low=sum(1 for i in items if i.band == "Low"),
        by_code=dict(by_code), match_methods=_methods(ctx.recon),
        n_matched=len(ctx.recon["payout_match"]),
        matched_ids={ctx.payouts[pi]["payout_id"] for pi in ctx.recon["payout_match"]},
        total_debit_value=sum(d["amount"] for d in ctx.debits if not d["ignored"]),
        daily_payouts=_daily(ctx.payouts),
    )
    if reports:
        log("6/6 Writing reports ...")
        from .report_pdf import build_pdf
        from .report_xlsx import build_xlsx
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^A-Za-z0-9]+", "_", client).strip("_")
        result["pdf_path"] = str(build_pdf(result, out / f"{slug}_GapCheck_{run_id}.pdf"))
        result["xlsx_path"] = str(build_xlsx(result, out / f"{slug}_GapCheck_{run_id}.xlsx"))
        manifest = dict(run_id=run_id, version=__version__, client=client, generated=result["generated"].isoformat(),
                        input_hashes=hashes, config=cfg.to_dict(), counts=dict(payouts=result["n_payouts"], debits=result["n_debits"],
                        flagged=result["n_flagged"], exposure=result["exposure"]))
        (out / f"{slug}_GapCheck_{run_id}_manifest.json").write_text(json.dumps(manifest, indent=2, default=list), encoding="utf-8")
    return result


def _daily(payouts):
    d = defaultdict(int)
    for p in payouts:
        d[p["dt"].date().isoformat()] += 1
    return dict(sorted(d.items()))


def _methods(rec):
    m = defaultdict(int)
    for _, (_, method) in rec["payout_match"].items():
        m[method] += 1
    return dict(m)
