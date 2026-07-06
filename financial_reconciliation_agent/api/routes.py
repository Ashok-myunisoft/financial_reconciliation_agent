

from fastapi import APIRouter, UploadFile, File, HTTPException
import json
import os

from services.loader import load_json
from services.parser import extract_transactions
from tools.compare_tool import compare_transactions
from tools.report_tool import build_report

router = APIRouter()




def _run_reconciliation(
    data1: dict | list,
    data2: dict | list,
    label1: str = "json_a",
    label2: str = "json_b",
) -> dict:
   
    txns1 = extract_transactions(data1)
    txns2 = extract_transactions(data2)

    # Compare — returns: matched, mismatched, added, removed, summary
    result = compare_transactions(txns1, txns2, label1, label2)

    # Build formatted report (for display/export)
    report = build_report(result, label1, label2)

    return {
        "summary":      result["summary"],
        "matched":    result["matched"],
        "mismatched":      result["mismatched"],
        "added":        result["added"],
        "removed":      result["removed"],
        "generated_at": report["generated_at"],
    }



@router.get("/")
def home():
    return {
        "message": "Financial Reconciliation Agent Running",
        "endpoints": {
            "GET  /":          "Info",
            "GET  /health":    "Health check",
            "GET  /reconcile": "Reconcile default data files",
            "POST /reconcile": "Upload two JSON files to reconcile",
        }
    }


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/reconcile")
def get_reconcile():
   
    try:
        data1  = load_json("data/GB_BANKSTATE_MAY2026.json")
        data2  = load_json("data/SBI_BANKSTATEMENT_MAY2026.json")
        result = _run_reconciliation(data1, data2, "GB_BANK", "SBI_BANK")
        return {"status": "success", "result": result}

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"Data file not found: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reconcile")
async def post_reconcile(
    statement1: UploadFile = File(..., description="First JSON file"),
    statement2: UploadFile = File(..., description="Second JSON file"),
):
   
    try:
        # Read uploads
        raw1 = await statement1.read()
        raw2 = await statement2.read()

        # Parse JSON — clear error if invalid
        try:
            data1 = json.loads(raw1)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid JSON in '{statement1.filename}': {e}"
            )

        try:
            data2 = json.loads(raw2)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid JSON in '{statement2.filename}': {e}"
            )

        # Labels from filenames (strip extension)
        label1 = os.path.splitext(statement1.filename or "json_a")[0]
        label2 = os.path.splitext(statement2.filename or "json_b")[0]

        result = _run_reconciliation(data1, data2, label1, label2)

        return {
            "status":  "success",
            "sources": {"statement1": label1, "statement2": label2},
            "result":  result,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))