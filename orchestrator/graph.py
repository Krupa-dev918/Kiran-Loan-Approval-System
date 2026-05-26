"""LangGraph orchestration: Profile -> Risk -> Decision -> Customer Msg -> Compliance."""
from typing import TypedDict, Any
from langgraph.graph import StateGraph, END
from agents import (applicant_profile, financial_risk, loan_decision,
                    customer_explanation, compliance)


class LoanState(TypedDict, total=False):
    application: dict[str, Any]
    profile_result: dict[str, Any]
    risk_result: dict[str, Any]
    decision_result: dict[str, Any]
    customer_result: dict[str, Any]
    compliance_result: dict[str, Any]


def _profile(s):  return {"profile_result": applicant_profile.run(s)}
def _risk(s):     return {"risk_result": financial_risk.run(s)}
def _decide(s):   return {"decision_result": loan_decision.run(s)}
def _customer(s): return {"customer_result": customer_explanation.run(s)}
def _comply(s):   return {"compliance_result": compliance.run(s)}


def build_graph():
    g = StateGraph(LoanState)
    g.add_node("profile", _profile)
    g.add_node("risk", _risk)
    g.add_node("decide", _decide)
    g.add_node("customer", _customer)
    g.add_node("comply", _comply)
    g.set_entry_point("profile")
    g.add_edge("profile", "risk")
    g.add_edge("risk", "decide")
    g.add_edge("decide", "customer")
    g.add_edge("customer", "comply")
    g.add_edge("comply", END)
    return g.compile()


GRAPH = build_graph()


def evaluate(application: dict) -> dict:
    final = GRAPH.invoke({"application": application})
    return {
        "applicant_id": application["applicant_id"],
        "profile": final["profile_result"],
        "risk": final["risk_result"],
        "decision": final["decision_result"],
        "customer": final["customer_result"],
        "compliance": final["compliance_result"],
    }
