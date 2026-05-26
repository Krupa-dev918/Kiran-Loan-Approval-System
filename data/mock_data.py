"""Mock data stores backing the MCP servers."""

APPLICANTS = {
    "A001": {"name": "Asha Rao", "age": 32, "income": 95000, "employment": "Salaried",
             "credit_history_years": 8, "defaults": 0, "kyc_complete": True},
    "A002": {"name": "Ravi Kumar", "age": 45, "income": 40000, "employment": "Self-Employed",
             "credit_history_years": 12, "defaults": 2, "kyc_complete": True},
    "A003": {"name": "Maya Singh", "age": 26, "income": 60000, "employment": "Salaried",
             "credit_history_years": 3, "defaults": 0, "kyc_complete": False},
}

RISK_RULES = {
    # Approval thresholds (must be met for clean approval).
    "min_credit_score": 650,
    "max_dti": 0.45,
    "max_loan_to_income": 6.0,
    "min_income": 25000,
    "approve_risk_score_max": 35,

    # Hard-reject thresholds (any one triggers Rejected).
    "reject_credit_score": 580,
    "reject_dti": 0.60,
    "reject_loan_to_income": 8.0,
    "reject_min_income": 15000,
    "reject_defaults": 3,
    "reject_risk_score": 65,

    "high_risk_locations": ["ZoneX"],
    "anomaly_amount_threshold": 5_000_000,
    "unstable_employment": ["Unemployed"],
}

CASE_LOG: list[dict] = []
