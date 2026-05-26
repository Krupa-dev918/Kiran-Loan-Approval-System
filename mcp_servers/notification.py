"""NotificationSystem MCP server — records actions and sends mock notifications."""
import uuid, datetime
from fastmcp import FastMCP
from data.mock_data import CASE_LOG

mcp = FastMCP("NotificationSystem")

@mcp.tool()
def send_notification(applicant_id: str, decision: str, summary: str) -> dict:
    case_id = f"CASE-{uuid.uuid4().hex[:8].upper()}"
    record = {
        "case_id": case_id,
        "applicant_id": applicant_id,
        "decision": decision,
        "summary": summary,
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "notification_sent": True,
    }
    CASE_LOG.append(record)
    return record

if __name__ == "__main__":
    mcp.run()
