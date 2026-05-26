"""DecisionSynthesis MCP server — combines agent signals into an auditable
three-way classification: Approved / Rejected / Requires Manual Review.
"""
from fastmcp import FastMCP
from data.mock_data import RISK_RULES

mcp = FastMCP("DecisionSynthesis")


@mcp.tool()
def compute_risk_score(credit_score: int, dti: float, loan_amount: float,
                       income: float, defaults: int) -> float:
    """Weighted 0-100 risk score (lower = safer)."""
    cs_part = max(0, (750 - credit_score)) / 750 * 40
    dti_part = min(dti, 1.0) * 30
    lti = (loan_amount / max(income, 1)) / 6
    lti_part = min(lti, 1.0) * 20
    default_part = min(defaults, 5) / 5 * 10
    return round(cs_part + dti_part + lti_part + default_part, 2)


@mcp.tool()
def classify_full(facts: dict) -> dict:
    """Three-way classifier driven by hard thresholds + risk score.

    `facts` must contain: credit_score, dti, loan_to_income, income, defaults,
    employment, kyc_complete, anomaly_detected, income_stability_score,
    risk_score.

    Returns: {decision, reject_reasons[], review_reasons[], positive_factors[]}.
    """
    r = RISK_RULES
    reject, review, positives = [], [], []

    # --- Hard reject conditions (any one trips Rejected) ---
    if facts["credit_score"] < r["reject_credit_score"]:
        reject.append(f"Credit score {facts['credit_score']} below reject floor "
                      f"{r['reject_credit_score']}")
    if facts["dti"] > r["reject_dti"]:
        reject.append(f"DTI {facts['dti']} exceeds reject ceiling {r['reject_dti']}")
    if facts["loan_to_income"] > r["reject_loan_to_income"]:
        reject.append(f"Loan-to-income {facts['loan_to_income']} exceeds "
                      f"{r['reject_loan_to_income']}")
    if facts["income"] < r["reject_min_income"]:
        reject.append(f"Monthly income {facts['income']} below minimum "
                      f"{r['reject_min_income']}")
    if facts["defaults"] >= r["reject_defaults"]:
        reject.append(f"{facts['defaults']} prior defaults (>= {r['reject_defaults']})")
    if facts["employment"] in r["unstable_employment"]:
        reject.append(f"Employment status '{facts['employment']}' is ineligible")
    if facts["risk_score"] >= r["reject_risk_score"]:
        reject.append(f"Composite risk score {facts['risk_score']} >= "
                      f"{r['reject_risk_score']}")

    # --- Soft / review conditions (push borderline cases to manual) ---
    if facts["credit_score"] < r["min_credit_score"]:
        review.append(f"Credit score {facts['credit_score']} below approval "
                      f"minimum {r['min_credit_score']}")
    if facts["dti"] > r["max_dti"]:
        review.append(f"DTI {facts['dti']} above approval ceiling {r['max_dti']}")
    if facts["loan_to_income"] > r["max_loan_to_income"]:
        review.append(f"Loan-to-income {facts['loan_to_income']} above "
                      f"{r['max_loan_to_income']}")
    if facts["income"] < r["min_income"]:
        review.append(f"Income {facts['income']} below preferred minimum "
                      f"{r['min_income']}")
    if facts["defaults"] >= 1:
        review.append(f"{facts['defaults']} prior default(s) in history")
    if not facts["kyc_complete"]:
        review.append("KYC documents incomplete")
    if facts["anomaly_detected"]:
        review.append("Anomaly flagged (high-risk location or unusual amount)")
    if facts["income_stability_score"] < 50:
        review.append(f"Low income stability score ({facts['income_stability_score']})")
    if facts["risk_score"] > r["approve_risk_score_max"]:
        review.append(f"Risk score {facts['risk_score']} above approval cutoff "
                      f"{r['approve_risk_score_max']}")

    # --- Positives (for explainability when Approved) ---
    if facts["credit_score"] >= 750:
        positives.append("Excellent credit score")
    if facts["dti"] <= 0.30:
        positives.append("Strong DTI headroom")
    if facts["income_stability_score"] >= 70:
        positives.append("Stable income profile")
    if facts["defaults"] == 0:
        positives.append("No prior defaults")
    if facts["kyc_complete"]:
        positives.append("KYC verified")

    if reject:
        decision = "Rejected"
    elif review:
        decision = "Requires Manual Review"
    else:
        decision = "Approved"

    return {
        "decision": decision,
        "reject_reasons": reject,
        "review_reasons": review,
        "positive_factors": positives,
    }


if __name__ == "__main__":
    mcp.run()
