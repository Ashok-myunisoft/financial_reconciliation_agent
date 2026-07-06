from langchain.agents import initialize_agent, AgentType
from services.llm_service import llm

from tools.compare_tool import (
    get_reconciliation_report,
    get_mismatched_transactions,
    get_summary_only,
)
from tools.missing_tool import get_missing_transactions
from tools.report_tool import get_audit_report

tools = [
    get_reconciliation_report,     
    get_mismatched_transactions,   
    get_missing_transactions,      
    get_summary_only,              
    get_audit_report,              
]

agent = initialize_agent(
    tools=tools,
    llm=llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True
)




def run_reconciliation(
    data1: dict | list,
    data2: dict | list,
    label1: str = "json_a",
    label2: str = "json_b",
) -> dict:
    
    from services.parser import extract_transactions
    from tools.compare_tool import compare_transactions

    s1 = extract_transactions(data1)
    s2 = extract_transactions(data2)
    return compare_transactions(s1, s2, label1, label2)