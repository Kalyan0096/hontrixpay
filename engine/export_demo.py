"""Run the V0 engine on the bundled synthetic data and export what the website demo shows.
Usage (from repo root): pip install -r engine/requirements.txt && python engine/export_demo.py"""
import json, shutil, sys, pathlib
HERE = pathlib.Path(__file__).parent; OUT = HERE.parent / "public" / "demo"; TMP = HERE / "_demo_out"
sys.path.insert(0, str(HERE))
from hontrix.gapcheck import run_gap_check
from hontrix.webapp import serialize
S = HERE / "demo" / "sample_data"; steps = []
r = run_gap_check("Sample NBFC (synthetic)", S/"sanction_master.csv", S/"payout_register.xlsx", S/"bank_statement_hdfc.csv", TMP, bank_template="hdfc", templates_dir=TMP/"t", log=steps.append)
d = serialize(r); d["steps"] = steps
d["items"] = [i for i in d["items"] if i["band"] in ("Critical", "High", "Medium")]
for k in ("daily", "weights", "thresholds"): d.pop(k, None)
OUT.mkdir(parents=True, exist_ok=True)
(OUT/"gapcheck.json").write_text(json.dumps(d, default=str, separators=(",", ":")))
shutil.copy(r["pdf_path"], OUT/"Sample_GapCheck_Summary.pdf"); shutil.copy(r["xlsx_path"], OUT/"Sample_GapCheck_Findings.xlsx"); shutil.rmtree(TMP)
print("exported", len(d["items"]), "items")
