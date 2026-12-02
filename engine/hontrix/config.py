"""Thresholds, check catalogue and risk weights (documented in the report appendix)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict

# code: (blueprint ref, label, base weight 0-100, recommended control)
CHECKS = {
    "UNAPPROVED_DEBIT": ("V0.12", "Unapproved bank debit", 96,
        "Put payouts behind an approval gateway and have the bank restrict the payout API to that gateway (IP / mTLS), so stolen credentials cannot be used directly."),
    "ACCT_MISMATCH": ("V0.6", "Payee account differs from KYC", 85,
        "Block payouts to any account that does not match the KYC record until a second person verifies the change."),
    "NO_LOAN_RECORD": ("V0.8", "Payout with no loan record", 80,
        "Validate loan ID, stage and KYC status against the sanction master before any payout is released."),
    "SHARED_ACCT": ("V0.10", "Shared payee account", 70,
        "Hold payouts to an account already used by another borrower; allowlist genuine joint accounts after review."),
    "OVER_SANCTION": ("V0.8", "Payout above sanction", 62,
        "Reject any payout above the sanctioned amount, and track cumulative payouts per loan."),
    "CUM_OVER_SANCTION": ("V0.8", "Cumulative payouts above sanction", 62,
        "Reject any payout above the sanctioned amount, and track cumulative payouts per loan."),
    "AMOUNT_MISMATCH": ("V0.13", "Payout and bank debit amounts differ", 58,
        "Reconcile every payout to its bank debit daily and escalate amount differences the same day."),
    "UNMATCHED_PAYOUT": ("V0.13", "Approved payout with no bank debit", 55,
        "Reconcile every approved payout to a bank debit daily; investigate approvals that never settled."),
    "DUPLICATE": ("V0.9", "Duplicate payout", 52,
        "Enforce idempotency and a duplicate window on loan, amount and account before release."),
    "IFSC_MISMATCH": ("V0.6", "Payee IFSC differs from KYC", 45,
        "Verify branch or bank changes against the KYC record before release."),
    "NAME_MISMATCH": ("V0.7", "Beneficiary name mismatch", 42,
        "Run penny-drop or account-name lookup before the first payout to any beneficiary, with a review queue for low scores."),
    "VELOCITY_ACCT": ("V0.11", "Per-account payout burst", 38,
        "Set velocity limits per beneficiary account and per time window."),
    "DATE_MISMATCH": ("V0.13", "Payout and bank debit dates differ", 25,
        "Alert when the bank debit date drifts from the payout date by more than the agreed window."),
    "HV_NEW_PAYEE": ("V0.11", "High-value payout to first-time payee", 20,
        "Add a cooling-off period or extra approval for high-value payouts to new beneficiaries."),
    "OFF_HOURS": ("V0.11", "Off-hours payout", 18,
        "Restrict payout release to approved hours; require break-glass approval outside them."),
    "VELOCITY_BOOK": ("V0.11", "Book-wide payout burst", 15,
        "Set book-level velocity and daily caps with an automatic hold when exceeded."),
}

BANDS = [("Critical", 80), ("High", 60), ("Medium", 35), ("Low", 0)]
REVIEW_BANDS = ("Critical", "High", "Medium")


@dataclass
class Config:
    name_match_threshold: float = 80.0
    duplicate_window_days: float = 7.0          # same loan + same amount
    duplicate_account_window_days: float = 3.0  # same account + same amount, different loan
    account_burst_count: int = 3
    account_burst_minutes: int = 60
    book_burst_sigma: float = 3.0
    book_burst_min_count: int = 15              # payouts in one clock hour
    off_hours_start: int = 22
    off_hours_end: int = 6
    high_value_new_payee: float = 300000.0
    amount_tolerance: float = 1.0               # Rs
    recon_date_window_days: int = 3
    unmatched_payout_grace_days: int = 3
    shared_account_min_borrowers: int = 2
    secondary_weight: float = 0.35              # weight of every flag after the strongest
    approved_statuses: tuple = ("APPROVED", "AUTHORISED", "AUTHORIZED", "RELEASED", "PAID", "SUCCESS", "SUCCESSFUL")
    ignore_debit_patterns: tuple = ("CHARGES", "CHRG", "GST", "SMS", "INTEREST", "TDS", "COMMISSION", "MAINTENANCE", "BANK FEE")
    ignore_debit_max_amount: float = 25000.0    # larger debits are never ignored on narration alone
    weights: dict = field(default_factory=lambda: {k: v[2] for k, v in CHECKS.items()})

    def to_dict(self):
        return asdict(self)


def load_config(path=None) -> Config:
    cfg = Config()
    if not path:
        return cfg
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for k, v in data.items():
        if k == "weights":
            cfg.weights.update(v)
        elif hasattr(cfg, k):
            setattr(cfg, k, tuple(v) if isinstance(v, list) else v)
        else:
            raise ValueError(f"Unknown config key: {k}")
    return cfg


def band_of(score: float) -> str:
    for name, floor in BANDS:
        if score >= floor:
            return name
    return "Low"
