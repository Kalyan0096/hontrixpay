"""Secure local file intake (V0.1), importers (V0.2) and column mapper with saved templates (V0.3)."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.isoformat(sep=" ")
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return str(int(v))
    return str(v).strip()


def read_rows(path, sheet=None):
    p = Path(path)
    ext = p.suffix.lower()
    if ext in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        wb = load_workbook(p, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        rows = [[_cell(c) for c in r] for r in ws.iter_rows(values_only=True)]
        wb.close()
        return rows
    if ext in (".csv", ".txt"):
        with open(p, newline="", encoding="utf-8-sig", errors="replace") as f:
            return [[c.strip() for c in r] for r in csv.reader(f)]
    raise ValueError(f"Unsupported file type '{ext}' for {p.name}. Export to .xlsx or .csv first.")


def norm_header(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


# canonical field -> accepted header aliases (normalised: lowercase letters and digits only). Order = preference.
_LOAN = ["loanid", "loanno", "loanaccountno", "loanaccountnumber", "loanacno", "lan", "loannumber", "agreementno", "loanaccount", "loanaccno",
         "contractno", "agreementnumber", "loanref"]
SCHEMAS = {
    "sanction": {
        "required": ["loan_id", "borrower_name", "kyc_account", "kyc_ifsc", "sanctioned_amount"],
        "aliases": {
            "loan_id": _LOAN,
            "borrower_name": ["borrowername", "customername", "applicantname", "nameofborrower", "nameoftheborrower", "clientname", "borrower", "customer", "name"],
            "kyc_account": ["kycaccount", "kycaccountno", "kycbankac", "kycbankaccount", "kycaccountnumber", "bankaccountno",
                            "bankaccountnumber", "borroweraccountno", "customeraccountno", "bankaccount", "bankacno", "bankacc", "kycac", "kycacno",
                            "borrowerbankaccount", "customerbankaccount", "accountnumber", "accountno", "acno"],
            "kyc_ifsc": ["kycifsc", "kycifsccode", "borrowerifsc", "bankifsc", "ifsccode", "ifsc"],
            "sanctioned_amount": ["sanctionedamount", "sanctionedamountrs", "sanctionamount", "sanctionedloanamount",
                                  "approvedamount", "sanctionedamt", "sanctionedamountinr", "sanctionamt", "approvedloanamount", "loanamount"],
            "sanction_date": ["sanctiondate", "dateofsanction", "sanctioneddate", "loandate"],
        },
    },
    "payout": {
        "required": ["payout_id", "loan_id", "amount", "payout_dt", "payee_account", "payee_ifsc"],
        "aliases": {
            "payout_id": ["payoutid", "payoutref", "payoutreference", "payoutno", "voucherno", "disbursementid",
                          "disbursementref", "disbursementno", "disbid", "paymentid", "paymentref", "transactionid", "txnid"],
            "loan_id": _LOAN,
            "amount": ["payoutamount", "disbursedamount", "disbursementamount", "amountrs", "netamount", "netdisbursed", "netdisbursedamount", "disbursedamt", "payoutamountrs", "amountinr", "amount", "amt"],
            "payout_dt": ["payoutdatetime", "payoutdate", "disbursementdatetime", "disbursementdate", "disbursedon",
                          "paymentdate", "paymentdatetime", "disbdate", "disbursementdt", "payoutdt", "initiatedon", "datetime", "date"],
            "payee_account": ["payeeaccount", "beneficiaryaccount", "beneficiaryacno", "beneficiaryaccountno",
                              "beneficiaryaccountnumber", "payeeaccountno", "creditaccount", "beneficiarybankaccount", "beneficiaryac",
                              "beneficiaryacno", "payeeac", "payeeacno", "beneficiarybankaccountno", "bankaccountno", "bankaccount",
                              "accountnumber", "accountno"],
            "payee_ifsc": ["payeeifsc", "beneficiaryifsc", "beneficiaryifsccode", "creditifsc", "ifsccode", "ifsc"],
            "payee_name": ["nameasperbank", "nameasreturnedbybank", "bankreturnedname", "verifiedname", "beneficiaryname",
                           "payeename", "accountholdername", "creditaccountname", "namereturned", "namereturnedbybank",
                           "nameasreturned", "beneficiarynameasperbank", "bankverifiedname", "pennydropname", "accountname"],
            "approval_status": ["approvalstatus", "approvalstate", "payoutstatus", "approved", "status"],
            "approved_by": ["approvedby", "approver", "checker", "authorisedby", "authorizedby", "checkedby"],
            "utr": ["utrno", "utrnumber", "utr", "bankreference", "bankrefno", "referenceno", "refno"],
        },
    },
    "bank": {
        "required": ["txn_date", "narration", "debit"],
        "aliases": {
            "txn_date": ["txndate", "transactiondate", "trandate", "postingdate", "date", "valuedate", "valuedt"],
            "narration": ["narration", "transactionremarks", "transactiondescription", "description", "particulars",
                          "remarks", "details"],
            "debit": ["withdrawalamt", "withdrawalamount", "withdrawalamountinr", "debitamount", "debit", "withdrawals",
                      "withdrawal", "dr"],
            "credit": ["depositamt", "depositamount", "depositamountinr", "creditamount", "credit", "deposits", "deposit", "cr"],
            "ref": ["chqrefno", "chqrefnumber", "refnochequeno", "chequerefno", "utrno", "utr", "referenceno", "refno",
                    "chqno", "chequeno"],
            "txn_id": ["transactionid", "txnid", "uniqueid"],
        },
    },
}

# Best-effort header names for common bank statement layouts. Verify against a real statement from each bank.
BANK_TEMPLATES = {
    "generic": {},
    "hdfc": {"txn_date": ["date"], "narration": ["narration"], "debit": ["withdrawalamt"], "credit": ["depositamt"], "ref": ["chqrefno"]},
    "icici": {"txn_date": ["transactiondate"], "narration": ["transactionremarks"], "debit": ["withdrawalamountinr"],
              "credit": ["depositamountinr"], "ref": ["chqrefno", "chequenumber"]},
    "sbi": {"txn_date": ["txndate"], "narration": ["description"], "debit": ["debit"], "credit": ["credit"], "ref": ["refnochequeno"]},
    "axis": {"txn_date": ["trandate"], "narration": ["particulars"], "debit": ["dr"], "credit": ["cr"], "ref": ["chqno"]},
}


FRIENDLY = {"loan_id": "loan ID", "borrower_name": "borrower name", "kyc_account": "KYC account", "kyc_ifsc": "KYC IFSC",
            "sanctioned_amount": "sanctioned amount", "payout_id": "payout ID", "amount": "amount", "payout_dt": "payout date and time",
            "payee_account": "payee account", "payee_ifsc": "payee IFSC", "txn_date": "date", "narration": "narration", "debit": "withdrawals"}


@dataclass
class Table:
    entity: str
    path: str
    sha256: str
    header_row: int
    mapping: dict                       # canonical field -> header text found in the file
    records: list = field(default_factory=list)   # dicts of canonical fields + "_row"
    blank_rows: int = 0
    preamble_rows: int = 0

    @property
    def file(self) -> str:
        return Path(self.path).name


def _aliases_for(entity, bank):
    al = {k: list(v) for k, v in SCHEMAS[entity]["aliases"].items()}
    if entity == "bank":
        for f, pref in BANK_TEMPLATES.get(bank, {}).items():
            al[f] = pref + [a for a in al[f] if a not in pref]
    return al


def load_table(path, entity, saved=None, sheet=None, bank="generic") -> Table:
    rows = read_rows(path, sheet)
    schema = SCHEMAS[entity]
    aliases = _aliases_for(entity, bank)
    best_i, best_n = None, 0
    for i, row in enumerate(rows[:60]):
        nh = {norm_header(c) for c in row if c}
        n = sum(1 for als in aliases.values() if any(a in nh for a in als))
        if n > best_n:
            best_i, best_n = i, n
    if best_i is None or best_n < min(3, len(schema["required"])):
        raise ValueError(
            f"{Path(path).name}: could not find a header row for the {entity} file. "
            f"Expected columns like: {', '.join(FRIENDLY[f] for f in schema['required'])}. "
            f"Check that this is the right file and that the first rows contain column names.")
    headers = rows[best_i]
    nh = [norm_header(h) for h in headers]
    mapping_idx = {}
    for f, als in aliases.items():
        if saved and saved.get(f) in headers:
            mapping_idx[f] = headers.index(saved[f])
            continue
        for a in als:
            if a in nh:
                mapping_idx[f] = nh.index(a)
                break
    missing = [f for f in schema["required"] if f not in mapping_idx]
    if missing:
        raise ValueError(
            f"{Path(path).name}: could not find the column for {', '.join(FRIENDLY.get(m, m) for m in missing)}.\n"
            f"Columns found: {', '.join(h for h in headers if h)}\n"
            f"Fix: set it in the client's mapping template, for example \"{entity}\": {{\"{missing[0]}\": \"<your column name>\"}}.")
    tbl = Table(entity, str(path), sha256_file(path), best_i + 1,
                {f: headers[i] for f, i in mapping_idx.items()}, preamble_rows=best_i)
    for k, row in enumerate(rows[best_i + 1:], start=best_i + 2):     # k = 1-based row number in the file
        if not any(c for c in row):
            tbl.blank_rows += 1
            continue
        rec = {f: (row[i] if i < len(row) else "") for f, i in mapping_idx.items()}
        rec["_row"] = k
        tbl.records.append(rec)
    return tbl


def template_path(tdir, client) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "_", client.lower()).strip("_") or "client"
    return Path(tdir) / f"{slug}.json"


def load_template(tdir, client) -> dict:
    p = template_path(tdir, client)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_template(tdir, client, tables) -> Path:
    Path(tdir).mkdir(parents=True, exist_ok=True)
    p = template_path(tdir, client)
    data = load_template(tdir, client)
    for t in tables:
        data[t.entity] = t.mapping
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return p
