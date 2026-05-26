"""FastAPI microservice — entrypoint for loan application requests."""
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from orchestrator.graph import evaluate
from data.mock_data import CASE_LOG

app = FastAPI(title="Loan Approval Agentic AI")


class LoanApplication(BaseModel):
    applicant_id: str
    age: int = Field(ge=18, le=100)
    income: float = Field(ge=0)
    employment_type: str
    credit_score: int = Field(ge=300, le=900)
    loan_amount: float = Field(gt=0)
    tenure_months: int = Field(ge=1)
    existing_liabilities: float = 0
    location: str = ""
    application_timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


@app.get("/health")
def health(): return {"status": "ok"}


@app.post("/loan/evaluate")
def loan_evaluate(payload: LoanApplication):
    try:
        return evaluate(payload.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cases")
def cases(): return CASE_LOG
