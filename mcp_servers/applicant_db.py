"""ApplicantDB MCP server — exposes applicant profile lookups."""
from fastmcp import FastMCP
from data.mock_data import APPLICANTS

mcp = FastMCP("ApplicantDB")

@mcp.tool()
def get_applicant(applicant_id: str) -> dict:
    """Return profile for an applicant id or empty dict if missing."""
    return APPLICANTS.get(applicant_id, {})

@mcp.tool()
def completeness_flags(applicant_id: str) -> dict:
    p = APPLICANTS.get(applicant_id, {})
    return {
        "kyc_complete": bool(p.get("kyc_complete")),
        "has_income": bool(p.get("income")),
        "has_employment": bool(p.get("employment")),
    }

if __name__ == "__main__":
    mcp.run()
