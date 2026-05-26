"""RiskRulesDB MCP server — exposes regulatory/risk thresholds."""
from fastmcp import FastMCP
from data.mock_data import RISK_RULES

mcp = FastMCP("RiskRulesDB")

@mcp.tool()
def get_rules() -> dict:
    return dict(RISK_RULES)

@mcp.tool()
def is_high_risk_location(location: str) -> bool:
    return location in RISK_RULES["high_risk_locations"]

if __name__ == "__main__":
    mcp.run()
