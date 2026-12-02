"""Risk score 0-100 (V0.14)."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .config import CHECKS, REVIEW_BANDS, band_of


@dataclass
class ScoredItem:
    item_id: str
    item_type: str
    amount: float
    score: int
    band: str
    codes: list
    findings: list
    loan_id: str
    dt: object
    payee: str
    src: list

    @property
    def labels(self):
        return [CHECKS[c][1] for c in self.codes]

    @property
    def needs_review(self):
        return self.band in REVIEW_BANDS


def score_items(findings, cfg):
    groups = defaultdict(list)
    for f in findings:
        groups[(f.item_type, f.item_id)].append(f)
    items = []
    for (itype, iid), fl in groups.items():
        fl.sort(key=lambda f: -f.weight)
        ws = [f.weight for f in fl]
        score = min(100.0, ws[0] + cfg.secondary_weight * sum(ws[1:]))
        src = []
        for f in fl:
            for s in f.src:
                if s not in src:
                    src.append(s)
        first = fl[0]
        items.append(ScoredItem(iid, itype, first.amount, int(round(score)), band_of(score), [f.code for f in fl], fl,
                                next((f.loan_id for f in fl if f.loan_id), ""), first.dt,
                                next((f.payee for f in fl if f.payee), ""), src))
    items.sort(key=lambda i: (-i.score, -i.amount, i.item_id))
    return items
