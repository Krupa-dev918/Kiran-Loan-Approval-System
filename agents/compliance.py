"""Compliance & Action Orchestrator Agent."""
from mcp_servers.notification import send_notification

def run(state: dict) -> dict:
    d = state["decision_result"]
    app = state["application"]
    action_map = {
        "Approved": "Loan approved; disbursement workflow triggered.",
        "Rejected": "Loan rejected; applicant notified with reasons.",
        "Requires Manual Review": "Routed to underwriter queue for manual review.",
    }
    action = action_map.get(d["classification"], "No action")
    rec = send_notification(
        applicant_id=app["applicant_id"],
        decision=d["classification"],
        summary=d["explanation"][:280],
    )
    return {
        "action_taken": action,
        "notification_sent": rec["notification_sent"],
        "case_id": rec["case_id"],
        "timestamp": rec["timestamp"],
        "summary": d["explanation"],
    }
