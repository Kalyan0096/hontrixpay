"""Local web interface for the Gap Check. Binds to 127.0.0.1 only: files never leave this machine."""
from __future__ import annotations

import json
import mimetypes
import re
import shutil
import threading
import traceback
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import __version__
from .config import CHECKS
from .gapcheck import run_gap_check
from .io_tables import load_table
from .synth import generate

UI_DIR = Path(__file__).parent / "ui"
WORK = Path.home() / ".hontrix-pay" / "workspace"
MAX_UPLOAD = 400 * 1024 * 1024
KINDS = {"sanction": "sanction", "payouts": "payout", "bank": "bank"}

LOCK = threading.Lock()
FILES = {}          # kind -> Path
JOB = dict(state="idle", steps=[], error=None, result=None, paths={})
PORT = 8765


def _dt(dt, with_time):
    return dt.strftime("%d %b %Y %H:%M" if with_time else "%d %b %Y") if dt else ""


def serialize(r):
    cfg = r["cfg"]
    matched = r["matched_ids"]
    items, unapproved_value, flagged_value = [], 0.0, 0.0
    flagged_by_day = {}
    for it in r["items"]:
        if it.needs_review:
            if "UNAPPROVED_DEBIT" in it.codes:
                unapproved_value += it.amount
            elif it.item_type == "payout" and it.item_id in matched:
                flagged_value += it.amount
            if it.item_type == "payout" and it.dt:
                k = it.dt.date().isoformat()
                flagged_by_day[k] = flagged_by_day.get(k, 0) + 1
        items.append(dict(
            id=it.item_id, type=it.item_type, amount=it.amount, score=it.score, band=it.band, codes=it.codes, labels=it.labels,
            loan=it.loan_id, date=_dt(it.dt, r["has_time"] or it.item_type == "debit"), payee=it.payee, src=it.src,
            findings=[dict(code=f.code, label=CHECKS[f.code][1], weight=round(f.weight, 1), detail=f.detail, evidence=f.evidence)
                      for f in it.findings]))
    bands = {b: sum(1 for i in r["items"] if i.band == b) for b in ("Critical", "High", "Medium", "Low")}
    by_code = [dict(code=c, label=CHECKS[c][1], ref=CHECKS[c][0], count=v["count"], exposure=v["exposure"],
                    weight=cfg.weights[c], control=CHECKS[c][3]) for c, v in r["by_code"].items()]
    by_code.sort(key=lambda x: -x["exposure"])
    daily = [dict(d=d, payouts=n, flagged=flagged_by_day.get(d, 0)) for d, n in r["daily_payouts"].items()]
    keys = ["name_match_threshold", "duplicate_window_days", "duplicate_account_window_days", "account_burst_count",
            "account_burst_minutes", "book_burst_min_count", "off_hours_start", "off_hours_end", "high_value_new_payee",
            "amount_tolerance", "recon_date_window_days", "unmatched_payout_grace_days"]
    return dict(
        run_id=r["run_id"], client=r["client"], version=r["version"], generated=r["generated"].strftime("%d %b %Y %H:%M"),
        period=[_dt(r["period_start"], False), _dt(r["period_end"], False)],
        stmt=[_dt(r["stmt_min"], False), _dt(r["stmt_max"], False)] if r["stmt_min"] else None,
        n_payouts=r["n_payouts"], n_debits=r["n_debits"], n_loans=r["n_loans"], n_flagged=r["n_flagged"], n_low=r["n_low"],
        n_matched=r["n_matched"], exposure=r["exposure"], n_unapproved=r["n_unapproved"], unapproved_value=unapproved_value,
        flagged_matched_value=flagged_value, total_debit_value=r["total_debit_value"], bands=bands, by_code=by_code, items=items,
        daily=daily, issues=r["issues"], match_methods=r["match_methods"], out_of_window=r["out_of_window"],
        ignored=dict(n=r["bank_info"]["n_ignored"], total=r["bank_info"]["ignored_total"]), has_time=r["has_time"],
        inputs=[dict(entity=t.entity, file=t.file, sha256=t.sha256, rows=len(t.records), header_row=t.header_row, mapping=t.mapping)
                for t in r["tables"]],
        thresholds={k: getattr(cfg, k) for k in keys},
        weights=[dict(code=c, label=v[1], ref=v[0], weight=cfg.weights[c], control=v[3]) for c, v in CHECKS.items()],
    )


def _run_job(client, bank_template):
    def log(m):
        JOB["steps"].append(m)
    try:
        res = run_gap_check(client, FILES["sanction"], FILES["payouts"], FILES["bank"], WORK / "out",
                            bank_template=bank_template, templates_dir=WORK / "templates", log=log)
        JOB["result"] = serialize(res)
        JOB["paths"] = dict(pdf=res["pdf_path"], xlsx=res["xlsx_path"])
        JOB["state"] = "done"
    except ValueError as e:
        JOB.update(state="error", error=str(e))
    except Exception as e:                                   # noqa: BLE001
        traceback.print_exc()
        JOB.update(state="error", error=f"Unexpected error: {type(e).__name__}: {e}")


def start_job(client, bank_template):
    with LOCK:
        if JOB["state"] == "running":
            return False
        JOB.update(state="running", steps=[], error=None, result=None, paths={})
    threading.Thread(target=_run_job, args=(client, bank_template), daemon=True).start()
    return True


class Handler(BaseHTTPRequestHandler):
    server_version = "HontrixPay"

    def log_message(self, *a):
        pass

    def _host_ok(self):
        return (self.headers.get("Host") or "").split(":")[0] in ("127.0.0.1", "localhost")

    def _json(self, obj, code=200):
        body = json.dumps(obj, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, download=None):
        data = Path(path).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._host_ok():
            return self._json({"error": "forbidden"}, 403)
        u = urlparse(self.path)
        if u.path == "/":
            return self._file(UI_DIR / "index.html")
        if u.path in ("/static/app.css", "/static/app.js"):
            return self._file(UI_DIR / u.path.split("/")[-1])
        if u.path == "/api/status":
            return self._json(dict(state=JOB["state"], steps=JOB["steps"], error=JOB["error"], version=__version__,
                                   files={k: v.name.split("__", 1)[-1] for k, v in FILES.items()}, has_result=JOB["result"] is not None))
        if u.path == "/api/result":
            return self._json(JOB["result"] or {})
        m = re.fullmatch(r"/api/download/(pdf|xlsx)", u.path)
        if m and JOB["paths"].get(m.group(1)):
            p = Path(JOB["paths"][m.group(1)])
            return self._file(p, p.name)
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        if not self._host_ok() or self.headers.get("X-Hontrix") != "1":
            return self._json({"error": "forbidden"}, 403)
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        n = int(self.headers.get("Content-Length") or 0)
        if u.path == "/api/upload":
            kind = q.get("kind")
            if kind not in KINDS or n > MAX_UPLOAD:
                return self._json({"error": "bad request"}, 400)
            name = re.sub(r"[^\w.\- ]", "_", Path(q.get("name", "file")).name)
            if Path(name).suffix.lower() not in (".xlsx", ".xlsm", ".csv", ".txt"):
                return self._json({"ok": False, "error": "Use an .xlsx or .csv export. Older .xls files need to be saved as .xlsx first."})
            up = WORK / "uploads"
            up.mkdir(parents=True, exist_ok=True)
            for old in up.glob(f"{kind}__*"):
                old.unlink()
            dest = up / f"{kind}__{name}"
            left = n
            with open(dest, "wb") as f:
                while left > 0:
                    chunk = self.rfile.read(min(1 << 20, left))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            FILES[kind] = dest
            return self._json(self._inspect(kind, q.get("bank", "generic")))
        body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        if u.path == "/api/inspect":
            kind = body.get("kind")
            if kind not in FILES:
                return self._json({"ok": False, "error": "No file uploaded yet."})
            return self._json(self._inspect(kind, body.get("bank", "generic")))
        if u.path == "/api/run":
            missing = [k for k in KINDS if k not in FILES]
            if missing:
                return self._json({"error": "Upload all three files first."}, 400)
            ok = start_job(body.get("client") or "Client", body.get("bank", "generic"))
            return self._json({"started": ok})
        if u.path == "/api/demo":
            d = WORK / "demo"
            generate(d)
            FILES.update(sanction=d / "sanction_master.csv", payouts=d / "payout_register.xlsx", bank=d / "bank_statement_hdfc.csv")
            ok = start_job("Sample NBFC", "hdfc")
            return self._json({"started": ok})
        if u.path == "/api/reset":
            FILES.clear()
            JOB.update(state="idle", steps=[], error=None, result=None, paths={})
            shutil.rmtree(WORK / "uploads", ignore_errors=True)
            shutil.rmtree(WORK / "demo", ignore_errors=True)
            shutil.rmtree(WORK / "out", ignore_errors=True)
            return self._json({"ok": True})
        self._json({"error": "not found"}, 404)

    @staticmethod
    def _inspect(kind, bank):
        try:
            t = load_table(FILES[kind], KINDS[kind], bank=bank)
        except ValueError as e:
            return dict(ok=False, error=str(e).replace(f"{kind}__", ""), name=FILES[kind].name.split("__", 1)[-1])
        except Exception as e:                               # noqa: BLE001
            return dict(ok=False, error=f"Could not read this file: {e}", name=FILES[kind].name.split("__", 1)[-1])
        return dict(ok=True, name=FILES[kind].name.split("__", 1)[-1], rows=len(t.records), mapped=len(t.mapping),
                    size=FILES[kind].stat().st_size)


def serve(port=8765, open_browser=True):
    global PORT
    PORT = port
    WORK.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"Hontrix Pay Gap Check is running at {url}\nFiles stay on this computer. Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
