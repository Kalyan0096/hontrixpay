"""Cleaning of accounts, IFSC, amounts, dates and Indian names (V0.5)."""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher

IFSC_RE = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")


def clean_account(x) -> str:
    if x is None:
        return ""
    s = str(x).strip().strip("'`\"")
    if not s or s.lower() in ("nan", "none", "null"):
        return ""
    if re.fullmatch(r"[\d.]+[eE][+-]?\d+", s):          # Excel scientific notation
        try:
            s = format(Decimal(s), "f")
        except InvalidOperation:
            pass
    s = re.sub(r"\.0+$", "", s)
    return re.sub(r"[\s\-_/]", "", s).upper()


def acct_key(a: str) -> str:
    return a.lstrip("0")


def clean_ifsc(x) -> str:
    s = re.sub(r"[\s\-_]", "", str(x or "")).upper()
    if len(s) == 11 and s[4] == "O":                    # letter O typed for zero
        s = s[:4] + "0" + s[5:]
    return s


def valid_ifsc(s: str) -> bool:
    return bool(IFSC_RE.match(s))


def valid_account(a: str) -> bool:
    return a.isdigit() and 9 <= len(a) <= 18


def mask_acct(a: str) -> str:
    return ("X" * max(0, len(a) - 4) + a[-4:]) if a else ""


def parse_amount(x):
    if x is None:
        return None
    s = str(x).strip()
    if not s or s.lower() in ("nan", "none", "null", "-"):
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    s = s.replace("\u20b9", "")
    s = re.sub(r"(?i)^\s*(rs\.?|inr)\s*", "", s)
    s = re.sub(r"(?i)\s*(dr|cr)\.?$", "", s)
    s = s.replace(",", "").replace(" ", "")
    try:
        v = float(s)
    except ValueError:
        return None
    if v != v:
        return None
    return -v if neg else v


_DT_FORMATS = [
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
    "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%d/%m/%y %H:%M:%S", "%d/%m/%y %H:%M", "%Y-%m-%d", "%d/%m/%Y",
    "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y", "%d-%b-%Y", "%d %b %Y", "%d-%b-%y", "%d %b %y", "%d.%m.%Y",
]


def parse_datetime(x):
    if x is None:
        return None
    s = str(x).strip()
    if not s:
        return None
    if re.fullmatch(r"\d{5}(\.\d+)?", s):               # Excel serial date
        v = float(s)
        if 20000 < v < 80000:
            return datetime(1899, 12, 30) + timedelta(days=v)
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------- names
_TITLES = {"MR", "MRS", "MS", "MISS", "MASTER", "SHRI", "SHREE", "SRI", "SMT", "SHRIMATI", "KUM", "KUMARI", "DR", "LATE"}
_VARIANTS = {
    "MOHAMMED": "MOHAMMAD", "MOHD": "MOHAMMAD", "MD": "MOHAMMAD", "MUHAMMAD": "MOHAMMAD", "MAHAMMAD": "MOHAMMAD",
    "SHAIKH": "SHAIK", "SK": "SHAIK", "SHEIKH": "SHAIK", "LAXMI": "LAKSHMI", "LAKSMI": "LAKSHMI",
    "VENKAT": "VENKATA", "SRINIVASA": "SRINIVAS", "REDDI": "REDDY", "NAYUDU": "NAIDU",
    "AHMED": "AHMAD", "AHAMED": "AHMAD", "SIVA": "SHIVA", "KRISHNAA": "KRISHNA",
}
_RELATION = re.compile(r"\b[SDWCH]\s*/\s*O\b|\bSON OF\b|\bDAUGHTER OF\b|\bWIFE OF\b|\bHUSBAND OF\b")


def name_tokens(name) -> list:
    s = str(name or "").upper()
    s = _RELATION.split(s)[0]                            # drop "S/O father" tails
    s = re.sub(r"[^A-Z\s]", " ", s)                      # dots, digits, punctuation
    toks = [t for t in s.split() if t not in _TITLES]
    return [_VARIANTS.get(t, t) for t in toks]


def norm_name_key(name) -> str:
    return " ".join(sorted(name_tokens(name)))


def _tok_sim(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if (len(a) == 1 and b.startswith(a)) or (len(b) == 1 and a.startswith(b)):
        return 0.9                                       # initial vs full word
    return SequenceMatcher(None, a, b).ratio()


def name_score(a, b) -> float:
    """0-100 similarity between a borrower name and a bank-returned name."""
    ta, tb = name_tokens(a), name_tokens(b)
    if not ta or not tb:
        return 0.0
    if sorted(ta) == sorted(tb):
        return 100.0
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    used, total = set(), 0.0
    for t in sorted(short, key=len, reverse=True):       # long words first so initials do not steal matches
        best, bi = 0.0, None
        for i, u in enumerate(long_):
            if i in used:
                continue
            s = _tok_sim(t, u)
            if s > best:
                best, bi = s, i
        if bi is not None:
            used.add(bi)
            total += best
    cover = total / len(short)
    pen = sum(0.03 if len(u) == 1 else 0.08 for i, u in enumerate(long_) if i not in used)
    score = max(0.0, cover - pen) * 100
    if len(ta) != len(tb):                               # "VENKATASUBBARAO" vs "VENKATA SUBBA RAO"
        score = max(score, SequenceMatcher(None, "".join(ta), "".join(tb)).ratio() * 100)
    return round(score, 1)
