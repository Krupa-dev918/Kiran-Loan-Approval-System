"""Financial Risk Analysis Agent."""
from mcp_servers.risk_rules import get_rules, is_high_risk_location

def run(state: dict) -> dict:
    app = state["application"]
    rules = get_rules()
    income = state["profile_result"]["effective_income"] or 1
    liabilities = app.get("existing_liabilities", 0)
    loan_amount = app["loan_amount"]
    credit_score = app["credit_score"]

    dti = round((liabilities + loan_amount / max(app["tenure_months"], 1)) / income, 3)
    cs_level = ("Low" if credit_score >= 750 else
                "Medium" if credit_score >= rules["min_credit_score"] else "High")
    loan_risk = ("High" if loan_amount / income > rules["max_loan_to_income"] else "Normal")
    anomaly = (loan_amount > rules["anomaly_amount_threshold"]
               or is_high_risk_location(app.get("location", "")))

    reasoning = (f"DTI={dti} (limit {rules['max_dti']}); credit={credit_score} "
                 f"({cs_level}); loan/income={round(loan_amount/income,2)}; "
                 f"anomaly={anomaly}")
    return {
        "dti": dti, "credit_score_risk": cs_level, "loan_amount_risk": loan_risk,
        "anomaly_detected": anomaly, "reasoning": reasoning, "rules": rules,
    }
