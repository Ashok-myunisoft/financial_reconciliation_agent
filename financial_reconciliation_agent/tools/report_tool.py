import json
import csv
import io
from datetime import datetime

try:
    from langchain.tools import tool
    LANGCHAIN = True
except ImportError:
    LANGCHAIN = False


FIELD_LABELS = {
    "_date":        "Date",
    "_account":     "Account Number",
    "_debit":       "Debit",
    "_credit":      "Credit",
    "_balance":     "Balance",
    "_description": "Description",
}




def _fmt_row(row: dict) -> dict:
    return {
        "status":         row.get("status"),
        "date":           row.get("date"),
        "account_number": row.get("account_number"),
        "debit":          row.get("debit"),
        "credit":         row.get("credit"),
        "balance":        row.get("balance"),
        "description":    row.get("description"),
        "matched_by":     row.get("matched_by"),
    }


def _fmt_mismatched_row(row: dict) -> dict:
    base = _fmt_row(row)
    base["changed_fields"] = {
        FIELD_LABELS.get(f, f): vals
        for f, vals in row.get("changed_fields", {}).items()
    }
    return base



def build_report(
    result: dict,
    label_a: str = "json_a",
    label_b: str = "json_b",
) -> dict:
    """
    Build structured report from compare_transactions() output.

    Returns:
    {
      "generated_at": "...",
      "labels":   { "a": "...", "b": "..." },
      "summary":  { counts + field_changes },
      "sections": {
        "matched":    [...],
        "mismatched": [...],   ← includes changed_fields showing which fields differ
        "added":      [...],
        "removed":    [...],
      }
    }
    """
    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "labels":  {"a": label_a, "b": label_b},
        "summary": result.get("summary", {}),
        "sections": {
            "matched":    [_fmt_row(r)            for r in result.get("unchanged", [])],
            "mismatched": [_fmt_mismatched_row(r)  for r in result.get("changed",   [])],
            "added":      [_fmt_row(r)            for r in result.get("added",     [])],
            "removed":    [_fmt_row(r)            for r in result.get("removed",   [])],
        },
    }



def print_report(report: dict):
    label_a  = report["labels"]["a"]
    label_b  = report["labels"]["b"]
    summary  = report["summary"]
    sections = report["sections"]

    SEP  = "=" * 65
    SEP2 = "-" * 65

    print(f"\n{SEP}")
    print(f"  RECONCILIATION REPORT")
    print(f"  {label_a}  vs  {label_b}")
    print(f"  Generated : {report['generated_at']}")
    print(SEP)

    
    print(f"\nSUMMARY")
    print(SEP2)
    print(f"  Total in {label_a:<22}: {summary.get('total_json_a', 0)}")
    print(f"  Total in {label_b:<22}: {summary.get('total_json_b', 0)}")
    print(SEP2)
    print(f"  {'Matched':<30}: {summary.get('unchanged_count', 0)}")
    print(f"  {'Mismatched':<30}: {summary.get('changed_count', 0)}")
    print(f"  {'Added (only in ' + label_b + ')':<30}: {summary.get('added_count', 0)}")
    print(f"  {'Removed (only in ' + label_a + ')':<30}: {summary.get('removed_count', 0)}")

    # Field-level breakdown
    fc = summary.get("field_changes", {})
    if any(fc.values()):
        print(f"\n  Field-level changes:")
        field_display = {
            "date_diff":        "Date",
            "account_diff":     "Account Number",
            "debit_diff":       "Debit",
            "credit_diff":      "Credit",
            "balance_diff":     "Balance",
            "description_diff": "Description",
        }
        for key, label in field_display.items():
            count = fc.get(key, 0)
            if count:
                print(f"    {label:<22}: {count} rows differ")

    
    if sections["mismatched"]:
        print(f"\n\nMISMATCHED ({len(sections['mismatched'])} rows)")
        print(SEP2)
        for row in sections["mismatched"]:
            print(f"  Date: {row.get('date') or 'N/A':<14} "
                  f"Acct: {row.get('account_number') or 'N/A':<18} "
                  f"[{row.get('matched_by', '')}]")
            for field_label, vals in row.get("changed_fields", {}).items():
                a_val = vals.get(label_a, vals.get("json_a"))
                b_val = vals.get(label_b, vals.get("json_b"))
                print(f"    {field_label:<22}: {label_a}={a_val}  →  {label_b}={b_val}")

    
    if sections["added"]:
        print(f"\n\nADDED — only in {label_b} ({len(sections['added'])} rows)")
        print(SEP2)
        for row in sections["added"]:
            print(f"  Date: {row.get('date') or 'N/A':<14} "
                  f"Acct: {row.get('account_number') or 'N/A':<18} "
                  f"Dr: {row.get('debit')}  Cr: {row.get('credit')}  "
                  f"Bal: {row.get('balance')}")

    if sections["removed"]:
        print(f"\n\nREMOVED — only in {label_a} ({len(sections['removed'])} rows)")
        print(SEP2)
        for row in sections["removed"]:
            print(f"  Date: {row.get('date') or 'N/A':<14} "
                  f"Acct: {row.get('account_number') or 'N/A':<18} "
                  f"Dr: {row.get('debit')}  Cr: {row.get('credit')}  "
                  f"Bal: {row.get('balance')}")

    print(f"\n\nMATCHED : {len(sections['matched'])} rows — all fields identical")
    print(f"\n{SEP}\n")




def export_csv(report: dict, section: str) -> str:
   
    rows = report["sections"].get(section, [])
    if not rows:
        return ""

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["status", "date", "account_number",
                    "debit", "credit", "balance", "description", "matched_by"],
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def export_all_csv(report: dict) -> dict[str, str]:
    
    return {s: export_csv(report, s)
            for s in ["matched", "mismatched", "added", "removed"]}




if LANGCHAIN:
    @tool(description=(
        "Generate formatted audit report from two JSON statements. "
        "Input: { \"stmt1\": [...], \"stmt2\": [...], \"label1\": \"...\", \"label2\": \"...\" }. "
        "Returns: matched, mismatched, added, removed with field-level detail."
    ))
    def get_audit_report(input_data: dict) -> str:
       
        from services.parser import extract_transactions
        from tools.compare_tool import compare_transactions

        s1 = extract_transactions(input_data.get("stmt1", []))
        s2 = extract_transactions(input_data.get("stmt2", []))
        la = input_data.get("label1", "json_a")
        lb = input_data.get("label2", "json_b")

        result = compare_transactions(s1, s2, la, lb)
        report = build_report(result, la, lb)
        print_report(report)
        return json.dumps(report, indent=2, default=str)




if __name__ == "__main__":
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
    from services.loader import load_json
    from services.parser import extract_transactions
    from tools.compare_tool import compare_transactions

    if len(sys.argv) < 3:
        print("Usage: python report_tool.py <file_a.json> <file_b.json>")
        sys.exit(1)

    import os
    la = os.path.splitext(os.path.basename(sys.argv[1]))[0]
    lb = os.path.splitext(os.path.basename(sys.argv[2]))[0]

    s1 = extract_transactions(load_json(sys.argv[1]))
    s2 = extract_transactions(load_json(sys.argv[2]))
    result = compare_transactions(s1, s2, la, lb)
    report = build_report(result, la, lb)
    print_report(report)