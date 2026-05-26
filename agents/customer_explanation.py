"""Customer-Friendly Loan Decision Explanation Agent.

Converts the technical decision payload into clear, reassuring language
for the end customer. Never uses technical or modeling vocabulary.
"""
import os, json

FORBIDDEN_TERMS = (
    "confidence score", "risk classification", "prediction probability",
    "model inference", "anomaly detection", "underwriting engine",
    "debt-to-income threshold", "decision node", "fraud signals",
    "agent reasoning", "dti", "risk score", "llm", "model",
)

SYSTEM_PROMPT = (
    "You are a friendly bank loan officer writing directly to a customer. "
    "Convert the structured loan decision JSON into a warm, clear message "
    "in plain everyday banking language. Keep it short, professional, and "
    "reassuring.\n\n"
    "Strict rules:\n"
    "- Do NOT use any AI, ML, or modeling vocabulary.\n"
    "- Do NOT mention these terms: confidence score, risk classification, "
    "prediction probability, model inference, anomaly detection, "
    "underwriting engine, debt-to-income threshold, decision node, fraud "
    "signals, agent reasoning, DTI, risk score, algorithm.\n"
    "- Refer to the customer in the second person (\"you\", \"your\").\n"
    "- Summary must be 2-4 simple sentences.\n"
    "- Produce EXACTLY this Markdown structure, with no extra headings or "
    "commentary outside it:\n\n"
    "## Loan Application Result\n\n"
    "**Decision:** <Approved | Rejected | Requires Manual Review>\n\n"
    "**Summary**\n<2-4 simple sentences explaining the decision in plain "
    "language>\n\n"
    "**What Happens Next**\n<clear next-step bullet points>\n\n"
    "**If Additional Documents Are Needed**\n<bulleted list of any "
    "documents required, or write 'No additional documents are required "
    "at this time.' when nothing is needed>\n"
)


def _fallback(decision: str) -> str:
    """Static, plain-language message used when Claude is unavailable."""
    if decision == "Approved":
        return (
            "## Loan Application Result\n\n"
            "**Decision:** Approved\n\n"
            "**Summary**\nYour loan application has been approved based on "
            "the income and document details provided. Your monthly income "
            "and repayment capacity meet our required criteria.\n\n"
            "**What Happens Next**\n"
            "- Our team will verify the submitted documents.\n"
            "- The loan amount will be processed shortly.\n"
            "- You will receive a confirmation notification once completed.\n\n"
            "**If Additional Documents Are Needed**\n"
            "No additional documents are required at this time.\n"
        )
    if decision == "Rejected":
        return (
            "## Loan Application Result\n\n"
            "**Decision:** Rejected\n\n"
            "**Summary**\nAt this time, we are unable to approve the loan "
            "application because the current income and financial details "
            "do not meet the minimum eligibility requirements. You may "
            "reapply after improving eligibility or by providing updated "
            "financial documents.\n\n"
            "**What Happens Next**\n"
            "- You can review your current financial profile and reapply "
            "when your eligibility improves.\n"
            "- Our customer support team is available to discuss the "
            "outcome with you.\n\n"
            "**If Additional Documents Are Needed**\n"
            "- Updated proof of income\n"
            "- Latest bank statements\n"
            "- Any existing loan-closure or repayment records\n"
        )
    return (
        "## Loan Application Result\n\n"
        "**Decision:** Requires Manual Review\n\n"
        "**Summary**\nYour application requires additional review before a "
        "final decision can be made. Some of the provided information "
        "needs verification by our team.\n\n"
        "**What Happens Next**\n"
        "- Our verification team will review your application.\n"
        "- You may be contacted for additional documents.\n"
        "- Final status will be shared after verification.\n\n"
        "**If Additional Documents Are Needed**\n"
        "- Recent income proof or salary slips\n"
        "- Updated KYC documents (if requested)\n"
        "- Any clarification on existing obligations\n"
    )


def _scrub(text: str) -> str:
    """Safety net — drop any banned phrases that slipped through."""
    cleaned = text
    for term in FORBIDDEN_TERMS:
        cleaned = cleaned.replace(term, "")
        cleaned = cleaned.replace(term.title(), "")
        cleaned = cleaned.replace(term.upper(), "")
    return cleaned


def run(state: dict) -> dict:
    d = state["decision_result"]
    app = state["application"]
    decision = d["classification"]

    payload = {
        "applicant_id": app["applicant_id"],
        "decision": decision,
        "reject_reasons": d.get("reject_reasons", []),
        "review_reasons": d.get("review_reasons", []),
        "positive_factors": d.get("positive_factors", []),
    }

    try:
        from anthropic import Anthropic
        client = Anthropic()
        msg = client.messages.create(
            model=os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"),
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": json.dumps(payload)}],
        )
        text = msg.content[0].text.strip()
        if not text or "**Decision:**" not in text:
            text = _fallback(decision)
    except Exception:
        text = _fallback(decision)

    return {"customer_message": _scrub(text)}
