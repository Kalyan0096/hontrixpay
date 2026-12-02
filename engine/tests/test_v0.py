import tempfile
from pathlib import Path

from hontrix.gapcheck import run_gap_check
from hontrix.normalise import clean_account, clean_ifsc, name_score, parse_amount
from hontrix.selftest import evaluate
from hontrix.synth import generate


def test_name_variants_match():
    for a, b in [("Ravi Kumar Kotha", "K RAVI KUMAR"), ("Mohammad Rafi", "MD RAFI"), ("Lakshmi Devi", "LAXMI DEVI"),
                 ("Smt. Padmavathi", "PADMAVATHI W/O RAMESH")]:
        assert name_score(a, b) >= 80


def test_name_mismatch_scores_low():
    assert name_score("Ravi Kumar", "Suresh Babu") < 50


def test_cleaning():
    assert clean_account("1.23456789012E+11") == "123456789012"
    assert clean_ifsc("hdfcO001234") == "HDFC0001234"
    assert parse_amount("Rs. 4,80,000.00") == 480000.0


def test_planted_cases_all_found():
    d = Path(tempfile.mkdtemp())
    gt = generate(d / "data")
    res = run_gap_check("T", d / "data/sanction_master.csv", d / "data/payout_register.xlsx", d / "data/bank_statement_hdfc.csv",
                        d / "out", bank_template="hdfc", templates_dir=d / "tpl", log=lambda *_: None)
    ev = evaluate(res, gt["cases"])
    assert ev["found"] == ev["expected"] and not ev["missed"]
    assert not ev["bad_decoys"] and not ev["stray_flagged"]
