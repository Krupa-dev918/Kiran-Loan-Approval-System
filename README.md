# Loan Approval — Multi-Agent Agentic AI

Microservices-based loan-approval system with a LangGraph orchestrator, four
domain agents, and FastMCP-backed context servers. Final rationale is generated
by Claude Sonnet 4.6.

## Architecture

```
Streamlit UI  →  FastAPI  →  LangGraph Orchestrator
                                  │
        ┌───────────┬─────────────┼─────────────┬──────────────┐
   ApplicantProfile  FinancialRisk  LoanDecision  Compliance
        │              │              │              │
   ApplicantDB    RiskRulesDB   DecisionSynthesis  NotificationSystem
                       (FastMCP servers)
```

Flow: **Profile → Risk → Decision (LLM) → Compliance/Notify**.
Output classes: `Approved`, `Rejected`, `Requires Manual Review`.

## Layout

| Path | Purpose |
|---|---|
| `ui/streamlit_app.py` | Chatbot UI |
| `api/main.py` | FastAPI microservice |
| `orchestrator/graph.py` | LangGraph workflow |
| `agents/` | 4 domain agents |
| `mcp_servers/` | FastMCP servers (ApplicantDB, RiskRulesDB, DecisionSynthesis, NotificationSystem) |
| `data/mock_data.py` | In-memory stores |

## Setup

```bash
cd loan_system
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then add your ANTHROPIC_API_KEY
./run.sh               # starts FastAPI :8000 + Streamlit :8501
```

## Try it

```bash
curl -X POST http://localhost:8000/loan/evaluate -H 'content-type: application/json' -d '{
  "applicant_id":"A001","age":32,"income":95000,"employment_type":"Salaried",
  "credit_score":720,"loan_amount":500000,"tenure_months":60,
  "existing_liabilities":5000,"location":"Bangalore"
}'
```

## Running MCP servers standalone (optional)

Each `mcp_servers/*.py` exposes its tools via FastMCP and can be launched
independently (`python mcp_servers/applicant_db.py`). The in-process Python
imports are the default for low-latency local runs; switch to remote MCP
transport by wiring `fastmcp.Client` in the agents.
