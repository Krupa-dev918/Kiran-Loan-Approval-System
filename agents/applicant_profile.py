"""Applicant Profile Agent."""
from mcp_servers.applicant_db import get_applicant, completeness_flags

def run(state: dict) -> dict:
    app = state["application"]
    profile = get_applicant(app["applicant_id"]) or {
        "income": app.get("income"), "employment": app.get("employment_type"),
        "credit_history_years": 0, "defaults": 0, "kyc_complete": False,
    }
    flags = completeness_flags(app["applicant_id"])
    income = profile.get("income") or app.get("income", 0)
    stability = min(100, int(profile.get("credit_history_years", 0) * 8 +
                             (50 if profile.get("employment") == "Salaried" else 25)))
    emp_risk = "Low" if profile.get("employment") == "Salaried" else "Medium"
    return {
        "profile": profile,
        "income_stability_score": stability,
        "employment_risk": emp_risk,
        "credit_history_summary": f"{profile.get('credit_history_years',0)} yrs, "
                                  f"{profile.get('defaults',0)} defaults",
        "completeness_flags": flags,
        "effective_income": income,
    }
