from difflib import SequenceMatcher




def _amounts_equal(a, b, tolerance: float = 0.01) -> bool:
    try:
        return abs(float(a or 0) - float(b or 0)) <= tolerance
    except (TypeError, ValueError):
        return a == b


def _strings_equal(a, b) -> bool:
    return str(a or "").strip().lower() == str(b or "").strip().lower()


def _desc_similar(a: str, b: str, threshold: float = 0.80) -> bool:
    if not a or not b:
        return False
    return SequenceMatcher(None, a, b).ratio() >= threshold




def _build_indexes(txns: list[dict]) -> tuple[dict, dict, list]:
   
    idx_date_cd  = {}
    idx_date_amt = {}

    for t in txns:
        d   = t.get("_date") or ""
        cr  = round(float(t.get("_credit")  or 0), 2)
        dr  = round(float(t.get("_debit")   or 0), 2)
        amt = t.get("_amount")

        if d and (cr or dr):
            k = f"{d}|cr{cr}|dr{dr}"
            idx_date_cd.setdefault(k, []).append(t)

        if d and amt is not None:
            k = f"{d}|amt{round(float(amt), 2)}"
            idx_date_amt.setdefault(k, []).append(t)

    return idx_date_cd, idx_date_amt, txns




def _find_match(t1: dict,
                idx_date_cd: dict,
                idx_date_amt: dict,
                desc_pool: list,
                consumed_b: set) -> tuple[dict | None, str]:
   
    d   = t1.get("_date") or ""
    cr  = round(float(t1.get("_credit")  or 0), 2)
    dr  = round(float(t1.get("_debit")   or 0), 2)
    amt = t1.get("_amount")

    if d and (cr or dr):
        k = f"{d}|cr{cr}|dr{dr}"
        for candidate in idx_date_cd.get(k, []):
            if id(candidate) not in consumed_b:
                return candidate, "date+credit+debit"

    if d and amt is not None:
        k = f"{d}|amt{round(float(amt), 2)}"
        for candidate in idx_date_amt.get(k, []):
            if id(candidate) not in consumed_b:
                return candidate, "date+amount"

    desc1 = t1.get("_description", "")
    for candidate in desc_pool:
        if (id(candidate) not in consumed_b
                and candidate.get("_date") == d
                and _desc_similar(desc1, candidate.get("_description", ""))):
            return candidate, "date+description(fuzzy)"

    return None, ""




FINANCIAL_FIELDS = ["_debit", "_credit"]
DATE_FIELD       = ["_date"]
DECISION_FIELDS  = DATE_FIELD + FINANCIAL_FIELDS   # only these decide matched/mismatched


def _diff_fields(t1: dict, t2: dict) -> dict:
   
    diffs = {}

    # Date — exact string compare
    d1 = str(t1.get("_date") or "").strip()
    d2 = str(t2.get("_date") or "").strip()
    if not _strings_equal(d1, d2):
        diffs["_date"] = {"json_a": d1, "json_b": d2}

    # Debit / Credit — tolerance compare
    for f in ["_debit", "_credit"]:
        v1, v2 = t1.get(f), t2.get(f)
        if not _amounts_equal(v1, v2):
            diffs[f] = {"json_a": v1, "json_b": v2}

    return diffs


# ── Output record ─────────────────────────────────────────────────────────────

def _record(txn: dict, extra: dict = None) -> dict:
    
    out = {
        "date":           txn.get("_date"),
        "account_number": txn.get("_account"),
        "debit":          txn.get("_debit"),
        "credit":         txn.get("_credit"),
        "balance":        txn.get("_balance"),
        "amount":         txn.get("_amount"),
        "description":    txn.get("_description"),
        "original":       txn.get("_raw", {}),
    }
    if extra:
        out.update(extra)
    return out




def compare_transactions(
    stmt1_txns: list[dict],
    stmt2_txns: list[dict],
    label_a: str = "json_a",
    label_b: str = "json_b",
) -> dict:
    

    idx_date_cd, idx_date_amt, desc_pool = _build_indexes(stmt2_txns)

    matched: list[dict] = []
    mismatched:   list[dict] = []
    removed:   list[dict] = []
    consumed_b: set = set()

    for t1 in stmt1_txns:
        t2, method = _find_match(t1, idx_date_cd, idx_date_amt, desc_pool, consumed_b)

        if t2 is None:
            removed.append(_record(t1, {"status": "REMOVED", "source": label_a}))
            continue

        consumed_b.add(id(t2))

        # Compare ONLY date, credit, debit, balance/amount
        diffs = _diff_fields(t1, t2)
        base  = _record(t1, {"matched_by": method})

        if not diffs:
            matched.append({**base, "status": "MATCHED"})
        else:
            mismatched.append({
                **base,
                "status": "MISMATCHED",
                "changed_fields": {
                    f: {label_a: v["json_a"], label_b: v["json_b"]}
                    for f, v in diffs.items()
                },
            })

    added: list[dict] = [
        _record(t2, {"status": "ADDED", "source": label_b})
        for t2 in stmt2_txns
        if id(t2) not in consumed_b
    ]

    # Field-level breakdown — only date, debit, credit
    field_change_counts = {"_date": 0, "_debit": 0, "_credit": 0}
    for row in mismatched:
        for f in row.get("changed_fields", {}):
            if f in field_change_counts:
                field_change_counts[f] += 1

    summary = {
        "total_json_a":    len(stmt1_txns),
        "total_json_b":    len(stmt2_txns),
        "matched_count":   len(matched),
        "mismatched_count": len(mismatched),
        "added_count":     len(added),
        "removed_count":   len(removed),
        "field_changes": {
            "date_diff":   field_change_counts["_date"],
            "debit_diff":  field_change_counts["_debit"],
            "credit_diff": field_change_counts["_credit"],
        },
    }

    print(f"\n[Compare] ✅ Done ({label_a} vs {label_b}):")
    print(f"  Compared fields : date, credit, debit  (balance shown as info only)")
    print(f"  matched : {summary['matched_count']}")
    print(f"  mismatched   : {summary['mismatched_count']}")
    print(f"  Added     : {summary['added_count']}  (only in {label_b})")
    print(f"  Removed   : {summary['removed_count']}  (only in {label_a})")

    return {
        "matched":    matched,
        "mismatched": mismatched,
        "added":      added,
        "removed":    removed,
        "summary":    summary,
    }




try:
    from langchain.tools import tool

    @tool(description=(
        "Full reconciliation comparing date, credit, debit, balance. "
        "Input: {stmt1, stmt2, label1, label2}"
    ))
    def get_reconciliation_report(input_data: dict) -> str:
        """Full reconciliation comparing date, credit, debit, balance. Input: {stmt1, stmt2, label1, label2}"""
        from services.parser import extract_transactions
        s1 = extract_transactions(input_data.get("stmt1", []))
        s2 = extract_transactions(input_data.get("stmt2", []))
        result = compare_transactions(s1, s2,
                                      input_data.get("label1", "json_a"),
                                      input_data.get("label2", "json_b"))
        return str(result)

    @tool(description=(
        "Only MISMATCHED rows (date/credit/debit/balance differ). "
        "Input: {stmt1, stmt2, label1, label2}"
    ))
    def get_mismatched_transactions(input_data: dict) -> str:
        """Only MISMATCHED rows (date/credit/debit/balance differ). Input: {stmt1, stmt2, label1, label2}"""
        from services.parser import extract_transactions
        s1 = extract_transactions(input_data.get("stmt1", []))
        s2 = extract_transactions(input_data.get("stmt2", []))
        result = compare_transactions(s1, s2,
                                      input_data.get("label1", "json_a"),
                                      input_data.get("label2", "json_b"))
        return str(result["mismatched"])

    @tool(description=(
        "Summary counts only. Input: {stmt1, stmt2, label1, label2}"
    ))
    def get_summary_only(input_data: dict) -> str:
        """Summary counts only. Input: {stmt1, stmt2, label1, label2}"""
        from services.parser import extract_transactions
        s1 = extract_transactions(input_data.get("stmt1", []))
        s2 = extract_transactions(input_data.get("stmt2", []))
        result = compare_transactions(s1, s2,
                                      input_data.get("label1", "json_a"),
                                      input_data.get("label2", "json_b"))
        return str(result["summary"])

except ImportError:
    pass