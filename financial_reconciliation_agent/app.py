
import uvicorn
from fastapi import FastAPI

from api.routes import router

app = FastAPI(
    title="Financial Reconciliation Agent",
    description=(
        "Universal engine: upload ANY two JSON files. "
        "Auto-detects field names and structure. "
        "Returns mismatched, matched, added, removed."
    ),
    version="2.0.0"
)

app.include_router(router)




@app.get("/health")
def health_check():
    return {
        "status":  "success",
        "message": "Financial Reconciliation Agent v2.0 is running",
        "features": [
            "Universal JSON parser — any field names, any structure",
            "Match strategy: date+credit+debit → date+amount → date+balance → fuzzy",
            "4 buckets: matched, mismatched, added, removed",
            "No hardcoded field names — works for any JSON",
        ]
    }




if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )