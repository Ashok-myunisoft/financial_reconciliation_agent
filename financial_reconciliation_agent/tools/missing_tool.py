
from langchain.tools import tool


def find_missing_transactions(
    stmt1_txns: list[dict],
    stmt2_txns: list[dict],
    source1_label: str = "statement1",
    source2_label: str = "statement2"
) -> dict:
    def make_key(t):
        if t.get("_id"):
            return t["_id"].strip().lower()
        if t.get("_date") and t.get("_amount") is not None:
            return f"{t['_date']}|{round(float(t['_amount']), 2)}"
        return None

    keys1 = {make_key(t) for t in stmt1_txns if make_key(t)}
    keys2 = {make_key(t) for t in stmt2_txns if make_key(t)}

    missing_in_stmt2 = [t for t in stmt1_txns if make_key(t) and make_key(t) not in keys2]
    missing_in_stmt1 = [t for t in stmt2_txns if make_key(t) and make_key(t) not in keys1]

    return {
        f"only_in_{source1_label}": missing_in_stmt2,
        f"only_in_{source2_label}": missing_in_stmt1,
        "summary": {
            f"only_in_{source1_label}": len(missing_in_stmt2),
            f"only_in_{source2_label}": len(missing_in_stmt1),
            "total_missing": len(missing_in_stmt2) + len(missing_in_stmt1)
        }
    }


@tool
def get_missing_transactions(stmt1_path: str, stmt2_path: str) -> str:
   
    import os
    from services.loader import load_json
    from services.parser import extract_transactions

    label1 = os.path.splitext(os.path.basename(stmt1_path))[0]
    label2 = os.path.splitext(os.path.basename(stmt2_path))[0]

    stmt1 = extract_transactions(load_json(stmt1_path))
    stmt2 = extract_transactions(load_json(stmt2_path))

    return str(find_missing_transactions(stmt1, stmt2, label1, label2))