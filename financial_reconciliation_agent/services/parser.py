


import re
import json
from dateutil import parser as dateparser




FIELD_KEYWORDS = {
    "_id": [
        "transaction_id", "txn_id", "reference_number", "ref_no",
        "ref_number", "trans_id", "cheque_no", "cheque_number",
        "chq_no", "voucher_no", "doc_no", "utr_no", "utr",
        "instrument_no", "reference", "ref", "id"
        # NOTE: bare "no" and "num" removed — too ambiguous
    ],
    "_account": [
        "account_number", "account_no", "acct_number", "acct_no",
        "acc_number", "acc_no", "account_id", "account_code",
        "gl_account", "ledger_account", "bank_account_number",
        "bank_account", "account_ref", "account", "acct", "acc"
    ],
    "_date": [
        "transaction_date", "txn_date", "tran_date", "value_date",
        "posting_date", "entry_date", "booking_date", "effective_date",
        "trade_date", "voucher_date", "doc_date", "trans_dt",
        "date", "dt", "on", "day"
    ],
    "_description": [
        "transaction_description", "tran_desc", "txn_desc",
        "narration", "particulars", "description", "narrative",
        "remarks", "details", "detail", "memo", "note", "notes", "desc"
    ],
    "_amount": [
        "transaction_amount", "tran_amount", "net_amount", "gross_amount",
        "total_amount", "amount", "amt", "total", "sum", "value"
    ],
    "_credit": [
        "credit_amount", "cr_amount", "credited", "deposits",
        "credit", "cr", "deposit", "receipt", "in"
    ],
    "_debit": [
        "debit_amount", "dr_amount", "debited", "withdrawals",
        "debit", "dr", "withdrawal", "payment", "out"
    ],
    "_balance": [
        "closing_balance", "running_balance", "book_balance",
        "ledger_balance", "net_balance", "available_balance",
        "balance_amount", "balance", "bal", "closing", "available"
    ],
}


_ALIAS_TO_FIELD: dict[str, str] = {}
for _field, _aliases in FIELD_KEYWORDS.items():
    for _alias in _aliases:
        _ALIAS_TO_FIELD[_alias.lower()] = _field




def normalize_amount(value) -> float | None:
   
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() in ("none", "null", "-", "", "n/a"):
        return None

    s = re.sub(r"[₹$€£¥\s]", "", s)                        # strip currency + spaces
    s = re.sub(r"\s*(Dr|Cr|DR|CR)\s*$", "", s, flags=re.IGNORECASE)  # strip Dr/Cr suffix

    negative = False
    if s.startswith("(") and s.endswith(")"):               # accounting negative (500.00)
        negative = True
        s = s[1:-1]

    s = s.replace(",", "").strip()                           # remove all commas

    try:
        result = round(float(s), 2)
        return -result if negative else result
    except (ValueError, TypeError):
        return None




def normalize_date(value) -> str | None:
  
    if not value:
        return None
    s = str(value).strip()
    try:
        import re
        # If starts with 4-digit year → yyyy-mm-dd format, no dayfirst needed
        if re.match(r'^\d{4}[-/]\d{1,2}[-/]\d{1,2}$', s):
            parsed = dateparser.parse(s, dayfirst=False)
        else:
            parsed = dateparser.parse(s, dayfirst=True)
        return parsed.strftime("%Y-%m-%d") if parsed else None
    except (ValueError, TypeError, OverflowError):
        return None




def normalize_description(value) -> str:
   
    if not value:
        return ""
    s = str(value).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ── Field detector ────────────────────────────────────────────────────────────

def detect_field_map(sample_keys: list[str]) -> dict[str, str]:
  
    mapping: dict[str, str] = {}
    used_internal: set[str] = set()

    def _try_assign(raw_key: str, internal: str) -> bool:
        if internal not in used_internal:
            mapping[raw_key] = internal
            used_internal.add(internal)
            return True
        return False

    norm_keys = {k: k.lower().strip().replace(" ", "_").replace("-", "_")
                 for k in sample_keys}

    # Pass 1 — EXACT match
    for raw_key, norm in norm_keys.items():
        if norm in _ALIAS_TO_FIELD and raw_key not in mapping:
            _try_assign(raw_key, _ALIAS_TO_FIELD[norm])

    # Pass 2 — raw key is substring of an alias
    for raw_key, norm in norm_keys.items():
        if raw_key in mapping:
            continue
        for alias, internal in _ALIAS_TO_FIELD.items():
            if norm in alias and internal not in used_internal:
                _try_assign(raw_key, internal)
                break

    # Pass 3 — alias is substring of raw key (e.g. "date" inside "txn_date_time")
    for raw_key, norm in norm_keys.items():
        if raw_key in mapping:
            continue
        for alias, internal in _ALIAS_TO_FIELD.items():
            if alias in norm and len(alias) >= 3 and internal not in used_internal:
                _try_assign(raw_key, internal)
                break

    return mapping



def build_identity(txn: dict, index: int) -> str:
   
    _id   = (txn.get("_id") or "").strip()
    _date = (txn.get("_date") or "").strip()
    _amt  = txn.get("_amount")
    _cr   = txn.get("_credit")
    _dr   = txn.get("_debit")
    _desc = (txn.get("_description") or "").strip()

    if _id:
        return f"id:{_id}"

    if _date and _amt is not None:
        return f"{_date}|amt:{round(float(_amt), 2)}"

    if _date and (_cr is not None or _dr is not None):
        return f"{_date}|cr:{round(float(_cr or 0), 2)}|dr:{round(float(_dr or 0), 2)}"

    if _date and _desc:
        return f"{_date}|{_desc[:40]}"

    return f"idx:{index}"




def normalize_transaction(raw_txn: dict, field_map: dict, index: int) -> dict:
   
    normalized: dict = {
        "_id":          None,
        "_date":        None,
        "_account":     None,
        "_description": "",
        "_amount":      None,
        "_credit":      None,
        "_debit":       None,
        "_balance":     None,
        "_raw":         raw_txn,
    }

    for raw_key, internal_key in field_map.items():
        raw_value = raw_txn.get(raw_key)

        if internal_key == "_date":
            normalized["_date"] = normalize_date(raw_value)

        elif internal_key == "_description":
            normalized["_description"] = normalize_description(raw_value)

        elif internal_key in ("_id", "_account"):
            val = str(raw_value).strip() if raw_value not in (None, "", "None") else None
            normalized[internal_key] = val

        elif internal_key in ("_amount", "_credit", "_debit", "_balance"):
            normalized[internal_key] = normalize_amount(raw_value)

   
    if normalized["_amount"] is None:
        cr = normalized["_credit"]
        dr = normalized["_debit"]
        if cr is not None and dr is None:
            normalized["_amount"] = cr        # pure credit txn
        elif dr is not None and cr is None:
            normalized["_amount"] = dr        # pure debit txn
       
    
    normalized["_identity"] = build_identity(normalized, index)

    return normalized




def extract_transactions(data: list | dict) -> list[dict]:
   
    txn_list = _find_transaction_list(data)

    if not txn_list:
        print("[Parser] ⚠️  No transactions found in JSON")
        return []

    print(f"[Parser] Found {len(txn_list)} raw transactions")

    sample_keys = list(txn_list[0].keys())
    field_map   = detect_field_map(sample_keys)

    print("[Parser] Field map detected:")
    for raw_key, internal in field_map.items():
        print(f"  '{raw_key}' → '{internal}'")

    normalized = []
    for i, txn in enumerate(txn_list):
        try:
            normalized.append(normalize_transaction(txn, field_map, i))
        except Exception as e:
            print(f"[Parser] ⚠️  Skipping txn {i}: {e}")

    print(f"[Parser] ✅ Normalized {len(normalized)} transactions")
    return normalized




def _find_transaction_list(data) -> list[dict]:
    
    if isinstance(data, list) and data and isinstance(data[0], dict):
        return data

    if isinstance(data, dict):
        candidates = []
        for value in data.values():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                candidates.append(value)
            elif isinstance(value, dict):
                nested = _find_transaction_list(value)
                if nested:
                    candidates.append(nested)
        if candidates:
            return max(candidates, key=len)

    return []




def print_summary(txns: list[dict], label: str = "Statement"):
    print(f"\n[Parser] === {label} Summary ===")
    print(f"  Total : {len(txns)}")
    dates   = [t["_date"] for t in txns if t["_date"]]
    credits = [t["_credit"] for t in txns if t["_credit"]]
    debits  = [t["_debit"] for t in txns if t["_debit"]]
    if dates:
        print(f"  Date range : {min(dates)} → {max(dates)}")
    if credits:
        print(f"  Total CR   : {round(sum(credits), 2)}")
    if debits:
        print(f"  Total DR   : {round(sum(debits), 2)}")
    print()


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample.json"
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    txns = extract_transactions(raw)
    print_summary(txns, label=path)
    if txns:
        first = {k: v for k, v in txns[0].items() if k != "_raw"}
        print(json.dumps(first, indent=2, default=str))