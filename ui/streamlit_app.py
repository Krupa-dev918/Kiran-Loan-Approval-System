"""Streamlit chatbot UI for loan application submission.

Only the latest applicant's evaluation is shown; prior results are replaced.
"""
import os, re, httpx, streamlit as st

API = os.getenv("LOAN_API", "http://localhost:8000")

LOCATIONS = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad",
             "Pune", "Kolkata", "Ahmedabad", "Other"]
EMPLOYMENT_TYPES = ["Salaried", "Self-Employed", "Business", "Freelancer"]

LOAN_MIN = 50_000          # strictly greater than this
LOAN_MAX = 50_00_000       # 50 lakh (₹5,000,000)


def fmt_inr(n) -> str:
    """Format an integer with Indian-style comma grouping: 5000000 -> 50,00,000."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "0"
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) <= 3:
        return sign + s
    last3, rest = s[-3:], s[:-3]
    pairs = []
    while len(rest) > 2:
        pairs.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        pairs.append(rest)
    return sign + ",".join(reversed(pairs)) + "," + last3


def field_error(msg):
    st.markdown(f'<div class="field-error">⚠️ {msg}</div>', unsafe_allow_html=True)


def field_warn(msg):
    st.markdown(f'<div class="field-warn">⚠️ {msg}</div>', unsafe_allow_html=True)


def field_info(msg):
    st.markdown(f'<div class="field-info">💡 {msg}</div>', unsafe_allow_html=True)

st.set_page_config(page_title="Loan Approval Agentic AI", page_icon="🏦", layout="wide")
st.title("🏦 Loan Approval — Multi-Agent AI")

# --- custom CSS for the decision card and surrounding layout ---
st.markdown(
    """
    <style>
      .decision-card {
        border-radius: 14px;
        padding: 22px 28px;
        margin: 12px 0 18px 0;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        border: 1px solid rgba(0,0,0,0.06);
        background: #ffffff;
      }
      .decision-card.approved  { background: linear-gradient(135deg,#e8f8ee 0%,#c8efd4 100%); }
      .decision-card.rejected  { background: linear-gradient(135deg,#fdecec 0%,#f7c8c8 100%); }
      .decision-card.review    { background: linear-gradient(135deg,#fff7e0 0%,#ffe7a8 100%); }
      .decision-label {
        font-size: 13px; font-weight: 600; letter-spacing: 0.08em;
        text-transform: uppercase; color: #555; margin-bottom: 6px;
      }
      .decision-value {
        font-size: 34px; font-weight: 800; line-height: 1.15;
        white-space: normal; word-break: break-word; color: #1a1a1a;
      }
      .decision-meta { font-size: 14px; color: #444; margin-top: 8px; }
      .applicant-chip {
        display:inline-block; padding: 4px 12px; border-radius: 999px;
        background: rgba(0,0,0,0.06); font-size: 13px; font-weight: 600;
        color:#333; margin-bottom: 8px;
      }
      .section-title { font-size: 18px; font-weight: 700; margin: 10px 0 6px 0; }
      .factor-pill {
        display:inline-block; margin: 4px 6px 4px 0; padding: 5px 10px;
        border-radius: 8px; background: #eef1f6; font-size: 13px; color:#222;
      }
      .decision-badge {
        display:inline-block; padding: 6px 14px; border-radius: 999px;
        font-size: 13px; font-weight: 700; letter-spacing: 0.05em;
        text-transform: uppercase; margin-bottom: 10px;
      }
      .decision-badge.approved { background:#1f9d55; color:#fff; }
      .decision-badge.rejected { background:#c0392b; color:#fff; }
      .decision-badge.review   { background:#d68910; color:#fff; }
      .reason-item {
        padding: 10px 14px; border-radius: 8px; margin: 6px 0;
        border-left: 4px solid #ccc; background: #fafbfc; font-size: 14px;
      }
      .reason-item.reject   { border-left-color:#c0392b; background:#fdecec; }
      .reason-item.review   { border-left-color:#d68910; background:#fff7e0; }
      .reason-item.positive { border-left-color:#1f9d55; background:#e8f8ee; }
      .customer-message {
        border-radius: 12px; padding: 18px 22px; margin: 12px 0;
        background: #f7f9fc; border: 1px solid #e3e8ef;
        font-size: 15px; line-height: 1.55; color: #1a1a1a;
      }
      .customer-message h2 { font-size: 20px; margin: 0 0 10px 0; color:#1a1a1a; }
      .customer-message strong { color:#1a1a1a; }
      .customer-message ul { margin: 6px 0 6px 18px; padding: 0; }
      .customer-message p { margin: 6px 0; }
      .field-error {
        color:#b32424; background:#fdecec; border-left:3px solid #c0392b;
        padding:6px 10px; margin:4px 0 10px 0; font-size:13px; border-radius:4px;
      }
      .field-warn {
        color:#8a5a00; background:#fff7e0; border-left:3px solid #d68910;
        padding:6px 10px; margin:4px 0 10px 0; font-size:13px; border-radius:4px;
      }
      .field-info {
        color:#1a4a7a; background:#eaf3fb; border-left:3px solid #2e7ec4;
        padding:6px 10px; margin:4px 0 10px 0; font-size:13px; border-radius:4px;
      }
      .form-status-ok {
        color:#155724; background:#d4edda; border:1px solid #c3e6cb;
        padding:10px 14px; border-radius:6px; font-weight:600; font-size:14px;
        margin:8px 0;
      }
      .form-status-err {
        color:#721c24; background:#f8d7da; border:1px solid #f5c6cb;
        padding:10px 14px; border-radius:6px; font-weight:600; font-size:14px;
        margin:8px 0;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- single-slot state: holds only the most recent submission/result ---
if "latest" not in st.session_state:
    st.session_state.latest = None  # dict | None

errors: dict[str, str] = {}

with st.sidebar:
    st.header("Applicant Data")

    # --- Applicant ID ---
    aid = st.text_input(
        "Applicant ID *", "A001",
        help="Unique identifier for the applicant. Letters, digits and "
             "underscores only (e.g. A001, CUST_2026_42).",
    )
    aid_stripped = (aid or "").strip()
    if not aid_stripped:
        errors["applicant_id"] = "Applicant ID is required."
    elif not re.fullmatch(r"[A-Za-z0-9_]+", aid_stripped):
        errors["applicant_id"] = "Only letters, numbers and underscore (_) allowed."
    if "applicant_id" in errors:
        field_error(errors["applicant_id"])

    # --- Age ---
    age = st.number_input(
        "Age *", min_value=0, max_value=120, value=32, step=1,
        help="Applicant's age in years. Must be between 21 and 60.",
    )
    if age < 21 or age > 60:
        errors["age"] = "Age must be between 21 and 60 years."
    if "age" in errors:
        field_error(errors["age"])

    # --- Monthly Income ---
    income = st.number_input(
        "Monthly Income (₹) *", min_value=0, max_value=10_000_000, value=95_000,
        step=1_000,
        help="Net take-home pay per month in INR. Must be greater than 0.",
    )
    if income <= 0:
        errors["income"] = "Monthly income must be greater than 0."
    if "income" in errors:
        field_error(errors["income"])
    else:
        field_info(f"Entered income: ₹{fmt_inr(income)} per month")

    # --- Employment Type ---
    emp = st.selectbox(
        "Employment Type *", EMPLOYMENT_TYPES, index=0,
        help="Choose the option that best describes the applicant's "
             "primary source of income.",
    )

    # --- Credit Score ---
    cs = st.slider(
        "Credit Score *", min_value=300, max_value=900, value=720, step=1,
        help="Bureau credit score on the 300-900 scale. 750+ is strong; "
             "below 650 is considered risky.",
    )
    if cs < 300 or cs > 900:
        errors["credit_score"] = "Credit score must be between 300 and 900."
    if "credit_score" in errors:
        field_error(errors["credit_score"])
    elif cs < 580:
        field_error(f"Credit score {cs} is very low and likely to be rejected.")
    elif cs < 650:
        field_warn(f"Credit score {cs} is below the recommended 650 — may require review.")

    # --- Loan Amount ---
    amt = st.number_input(
        "Loan Amount (₹) *", min_value=0, max_value=100_000_000, value=5_00_000,
        step=10_000,
        help=f"Loan principal in INR. Must be greater than ₹{fmt_inr(LOAN_MIN)} "
             f"and at most ₹{fmt_inr(LOAN_MAX)} (50 lakh).",
    )
    if amt <= LOAN_MIN:
        errors["loan_amount"] = f"Loan amount must be greater than ₹{fmt_inr(LOAN_MIN)}."
    elif amt > LOAN_MAX:
        errors["loan_amount"] = (f"Loan amount cannot exceed ₹{fmt_inr(LOAN_MAX)} "
                                 "(50 lakh).")
    if "loan_amount" in errors:
        field_error(errors["loan_amount"])
    else:
        field_info(f"Requested amount: ₹{fmt_inr(amt)}")

    # --- Tenure ---
    tenure = st.number_input(
        "Tenure (months) *", min_value=0, max_value=600, value=60, step=1,
        help="Loan repayment period in months. Allowed range: 6 to 360 "
             "months (6 months to 30 years).",
    )
    if tenure < 6 or tenure > 360:
        errors["tenure"] = "Tenure must be between 6 and 360 months."
    if "tenure" in errors:
        field_error(errors["tenure"])

    # --- Existing Liabilities ---
    liab = st.number_input(
        "Existing Liabilities (monthly ₹)", min_value=0, max_value=10_000_000,
        value=5_000, step=500,
        help="Sum of all current monthly EMI/obligations. Cannot be "
             "negative and cannot exceed monthly income.",
    )
    if liab < 0:
        errors["liabilities"] = "Existing liabilities cannot be negative."
    elif income > 0 and liab > income:
        errors["liabilities"] = ("Existing liabilities cannot exceed monthly "
                                 f"income (₹{fmt_inr(income)}).")
    if "liabilities" in errors:
        field_error(errors["liabilities"])
    elif liab > 0:
        field_info(f"Monthly obligations: ₹{fmt_inr(liab)}")

    # --- Location ---
    loc = st.selectbox(
        "Location *", [""] + LOCATIONS, index=3,  # default: Bangalore
        help="City / region of the applicant. This field is mandatory.",
    )
    if not loc:
        errors["location"] = "Please select a location."
    if "location" in errors:
        field_error(errors["location"])

    st.markdown("---")

    # --- Form status banner ---
    if errors:
        st.markdown(
            f'<div class="form-status-err">❌ {len(errors)} '
            f'issue{"s" if len(errors)!=1 else ""} need attention before '
            'you can submit.</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="form-status-ok">✅ All fields look good — ready to submit.</div>',
            unsafe_allow_html=True,
        )

    col_a, col_b = st.columns(2)
    submit = col_a.button(
        "Submit", type="primary", use_container_width=True,
        disabled=bool(errors),
        help=("Submit application for AI evaluation"
              if not errors else "Fix the highlighted issues to enable submit"),
    )
    clear = col_b.button("Clear", use_container_width=True,
                         help="Clear the current result panel")

if clear:
    st.session_state.latest = None

if submit and not errors:
    payload = {
        "applicant_id": aid_stripped, "age": int(age), "income": float(income),
        "employment_type": emp, "credit_score": int(cs), "loan_amount": float(amt),
        "tenure_months": int(tenure), "existing_liabilities": float(liab),
        "location": loc,
    }
    with st.spinner("Agents collaborating..."):
        try:
            r = httpx.post(f"{API}/loan/evaluate", json=payload, timeout=60)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            st.session_state.latest = {"error": str(e), "payload": payload}
        else:
            st.session_state.latest = {"payload": payload, "data": data}

# --- render only the latest result, replacing whatever was there before ---
latest = st.session_state.latest
if latest is None:
    st.info("Submit an application from the sidebar to see the evaluation.")
elif "error" in latest:
    st.error(f"API error: {latest['error']}")
    st.json(latest["payload"])
else:
    payload = latest["payload"]
    data = latest["data"]
    d = data["decision"]
    cls = d["classification"]
    icon = {"Approved": "🟢", "Rejected": "🔴",
            "Requires Manual Review": "🟡"}.get(cls, "⚪")
    css_class = {"Approved": "approved", "Rejected": "rejected",
                 "Requires Manual Review": "review"}.get(cls, "")

    # Centered content column so the card doesn't stretch edge-to-edge on wide screens.
    _, mid, _ = st.columns([1, 6, 1])
    with mid:
        st.markdown(
            f"""
            <div class="decision-card {css_class}">
              <div class="applicant-chip">Applicant ID: {payload['applicant_id']}</div>
              <span class="decision-badge {css_class}">{cls}</span>
              <div class="decision-label">Final Decision</div>
              <div class="decision-value">{icon}&nbsp;{cls}</div>
              <div class="decision-meta">Case ID: <code>{data['compliance']['case_id']}</code></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # --- Customer-friendly message (primary, plain-language view) ---
        customer_msg = (data.get("customer") or {}).get("customer_message", "")
        if customer_msg:
            st.markdown(f'<div class="customer-message">\n\n{customer_msg}\n\n</div>',
                        unsafe_allow_html=True)

        st.markdown(
            f'<div class="section-title">Action Taken</div>'
            f'<div>{data["compliance"]["action_taken"]}</div>',
            unsafe_allow_html=True,
        )

        # --- Internal review details (audit / staff view) ---
        with st.expander("Internal review details (for staff)"):
            m1, m2 = st.columns(2)
            m1.metric("Risk Score", f"{d['risk_score']} / 100")
            m2.metric("Confidence", f"{d['confidence']}%")

            reject_reasons = d.get("reject_reasons") or []
            review_reasons = d.get("review_reasons") or []
            positive_factors = d.get("positive_factors") or []

            if reject_reasons:
                st.markdown('<div class="section-title">❌ Rejection Reasons</div>',
                            unsafe_allow_html=True)
                for r in reject_reasons:
                    st.markdown(f'<div class="reason-item reject">{r}</div>',
                                unsafe_allow_html=True)
            if review_reasons and cls != "Approved":
                st.markdown('<div class="section-title">⚠️ Items Flagged for Review</div>',
                            unsafe_allow_html=True)
                for r in review_reasons:
                    st.markdown(f'<div class="reason-item review">{r}</div>',
                                unsafe_allow_html=True)
            if positive_factors and cls == "Approved":
                st.markdown('<div class="section-title">✅ Positive Factors</div>',
                            unsafe_allow_html=True)
                for r in positive_factors:
                    st.markdown(f'<div class="reason-item positive">{r}</div>',
                                unsafe_allow_html=True)

            st.markdown('<div class="section-title">Key Factors</div>',
                        unsafe_allow_html=True)
            st.markdown(
                "".join(f'<span class="factor-pill">{f}</span>' for f in d["key_factors"]),
                unsafe_allow_html=True,
            )

            st.markdown('<div class="section-title">Underwriter Notes</div>',
                        unsafe_allow_html=True)
            st.write(d["explanation"])

        with st.expander("Agent traces (full JSON)"):
            st.json(data)
