# Hontrix Pay V0 - Gap Check engine

Reads three exports (sanction master, payout register, bank statement) and writes a branded PDF summary,
a findings workbook and a run manifest. Runs fully locally: no network, no cloud upload, SHA-256 of every input recorded.
Pure Python with two small dependencies (openpyxl, reportlab); a 5,000-payout run takes about a second on an M3 / 8 GB Mac.

## Setup (macOS)
    brew install python@3.12            # skip if python3 --version already shows 3.10+
    cd hontrix-pay-v0
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt

## Prove it works (acceptance gate for the V0 build)
    python -m hontrix selftest --keep ./selftest_out     # synthetic data with planted fraud; must print PASS
    pytest -q

## Web interface (for demos and day-to-day use)
    python -m hontrix ui
Opens http://127.0.0.1:8765 in your browser: drop in the three files (or press "Run with demo data"), then browse the
overview, findings (J/K to move, 1/2/3 to mark Legit / Suspicious / Needs info) and the method page, and download the PDF and workbook.
It listens on 127.0.0.1 only, so nothing leaves the machine. "Delete uploaded files" in the sidebar wipes the working copies
(stored under ~/.hontrix-pay/workspace). Reviewer decisions are kept in the browser and can be exported as CSV.

## Run on client exports (command line)
    python -m hontrix gapcheck --client "Client Name" \
        --sanction sanction.xlsx --payouts payouts.xlsx --bank statement.csv --bank-template hdfc --out ./out

Column names are auto-mapped. The mapping used is saved to `templates/<client>.json`; edit it to fix a client's odd headers
(e.g. {"payout": {"payout_id": "Voucher No"}}) and re-run. Thresholds and weights: copy the keys you want to change into a JSON
file and pass `--config`. Export account-number columns as text, not numbers.

## Layout
    hontrix/io_tables.py   importers, header detection, column mapper, bank templates   (V0.1-V0.3)
    hontrix/prep.py        data quality gate, normalisation                              (V0.4, V0.5)
    hontrix/normalise.py   account/IFSC/amount/date cleaning, Indian name matching       (V0.5, V0.7)
    hontrix/recon.py       payout <-> bank debit matching                                (V0.12, V0.13)
    hontrix/checks.py      all detection checks                                          (V0.6-V0.13)
    hontrix/scoring.py     0-100 risk score and bands                                    (V0.14)
    hontrix/report_*.py    PDF, XLSX with Reviewer column, method appendix               (V0.15-V0.19)

## Before a real client run
* Verify the HDFC / ICICI / SBI / Axis header templates against a real statement from each bank (best-effort today).
* Check the generic mapper on the client's own files first; add client-specific narration patterns to ignore_debit_patterns.
* Weights and thresholds are working assumptions; tune them against the first real run and record precision per rule.
