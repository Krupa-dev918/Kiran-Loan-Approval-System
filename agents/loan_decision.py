"""Loan Decision Agent — synthesizes signals + LLM explanation."""
import os, json
from mcp_servers.decision_synthesis import compute_risk_score, classify_full


def _llm_explain(payload: dict) -> str:
    """Use Claude to produce an explainable, auditable rationale."""
    try:
        from anthropic import Anthropic
        client = Anthropic()
        msg = client.messages.create(
            model=os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"),
            max_tokens=400,
            system=("You are a senior credit underwriter. Given the structured "
                    "loan-evaluation JSON, write a concise, auditable rationale "
                    "(<=120 words) citing the key factors and the decision. "
                    "If the decision is Rejected, explicitly state the disqualifying "
                    "conditions. If Requires Manual Review, name the borderline factors."),
            messages=[{"role": "user", "content": json.dumps(payload)}],
        )
        return msg.content[0].text.strip()
    except Exception as e:
        return f"[LLM unavailable: {e}] Decision based on risk score and rules."


def run(state: dict) -> dict:
    prof = state["profile_result"]
    risk = state["risk_result"]
    app = state["application"]
    income = prof["effective_income"] or 1

    risk_score = compute_risk_score(
        credit_score=app["credit_score"], dti=risk["dti"],
        loan_amount=app["loan_amount"], income=income,
        defaults=prof["profile"].get("defaults", 0),
    )

    facts = {
        "credit_score": app["credit_score"],
        "dti": risk["dti"],
        "loan_to_income": round(app["loan_amount"] / income, 3),
        "income": income,
        "defaults": prof["profile"].get("defaults", 0),
        "employment": app.get("employment_type", ""),
        "kyc_complete": all(prof["completeness_flags"].values()),
        "anomaly_detected": risk["anomaly_detected"],
        "income_stability_score": prof["income_stability_score"],
        "risk_score": risk_score,
    }

    result = classify_full(facts)
    decision = result["decision"]

    # Confidence: high when clearly on one side; lower mid-range.
    if decision == "Approved":
        confidence = round(max(60.0, 100 - risk_score * 1.2), 1)
    elif decision == "Rejected":
        confidence = round(min(99.0, 50 + risk_score / 2 + len(result["reject_reasons"]) * 5), 1)
    else:
        confidence = round(60 - abs(50 - risk_score) / 2, 1)

    key_factors = [
        f"Credit score {app['credit_score']} ({risk['credit_score_risk']})",
        f"DTI {risk['dti']}",
        f"Loan-to-income {facts['loan_to_income']}",
        f"Income stability {prof['income_stability_score']}",
        f"Employment {facts['employment']}",
        f"Defaults {facts['defaults']}",
        f"Anomaly {facts['anomaly_detected']}",
    ]

    explanation = _llm_explain({
        "decision": decision,
        "risk_score": risk_score,
        "facts": facts,
        "reject_reasons": result["reject_reasons"],
        "review_reasons": result["review_reasons"],
        "positive_factors": result["positive_factors"],
        "rule_reasoning": risk["reasoning"],
    })

    return {
        "classification": decision,
        "risk_score": risk_score,
        "confidence": confidence,
        "key_factors": key_factors,
        "reject_reasons": result["reject_reasons"],
        "review_reasons": result["review_reasons"],
        "positive_factors": result["positive_factors"],
        "explanation": explanation,
    }
