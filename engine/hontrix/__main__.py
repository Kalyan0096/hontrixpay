import argparse
import sys

from .gapcheck import run_gap_check


def main():
    ap = argparse.ArgumentParser(prog="hontrix", description="Hontrix Pay V0 - Gap Check (runs locally, no upload)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gapcheck", help="analyse three exported files and write the PDF + XLSX report")
    g.add_argument("--client", required=True)
    g.add_argument("--sanction", required=True)
    g.add_argument("--payouts", required=True)
    g.add_argument("--bank", required=True)
    g.add_argument("--bank-template", default="generic", choices=["generic", "hdfc", "icici", "sbi", "axis"])
    g.add_argument("--out", default="out")
    g.add_argument("--config")
    g.add_argument("--templates-dir", default="templates")
    s = sub.add_parser("synth", help="write a synthetic dataset with planted fraud")
    s.add_argument("--out", default="demo_data")
    s.add_argument("--seed", type=int, default=7)
    t = sub.add_parser("selftest", help="synthetic run + check that every planted case is found")
    t.add_argument("--keep")
    m = sub.add_parser("samples", help="write extra sample datasets with different layouts")
    m.add_argument("--out", default="samples")
    u = sub.add_parser("ui", help="open the local web interface")
    u.add_argument("--port", type=int, default=8765)
    u.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    if a.cmd == "gapcheck":
        r = run_gap_check(a.client, a.sanction, a.payouts, a.bank, a.out, a.bank_template, a.config, a.templates_dir)
        print(f"\nRun {r['run_id']}: {r['n_payouts']} payouts, {r['n_flagged']} flagged, Rs {r['exposure']:,.0f} exposure")
        print(r["pdf_path"]); print(r["xlsx_path"])
    elif a.cmd == "samples":
        from .synth_variants import build_all
        for folder, bank in build_all(a.out):
            print(f"{folder}  (bank layout: {bank})")
    elif a.cmd == "ui":
        from .webapp import serve
        serve(a.port, not a.no_browser)
    elif a.cmd == "synth":
        from .synth import generate
        gt = generate(a.out, a.seed)
        print(f"Wrote {gt['n_payouts']} payouts, {gt['n_debits']} debits, {len(gt['cases'])} planted/decoy cases to {a.out}")
    else:
        from .selftest import main as st
        sys.exit(st(a.keep))


main()
