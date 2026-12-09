from decision.letter_generator import LetterGenerator
import json
import html
from core.auditor import Auditor
from pathlib import Path

import requests
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pymupdf as fitz


# ==================================================
# CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="TwinAi | Claims Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "http://127.0.0.1:8000"

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic-dataset"

NAVY = "#0B192F"
BLUE = "#2563EB"
TEAL = "#0D9488"
GREEN = "#059669"
ORANGE = "#D97706"
RED = "#DC2626"

COLORS = {
    "automatic": GREEN,
    "human_review": ORANGE,
    "fraud_review": RED
}

ROUTE_LABELS = {
    "automatic": "Automatic",
    "human_review": "Human Review",
    "fraud_review": "Fraud Review"
}

DECISION_LABELS = {
    "covered": "Covered",
    "not_covered": "Not Covered",
    "undetermined": "Undetermined"
}


# ==================================================
# PROFESSIONAL DESIGN
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #F1F5F9;
    color: #0F172A;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg, #0B192F, #142B46
    );
}

[data-testid="stSidebar"] * {
    color: #E2E8F0 !important;
}
[data-testid="stSidebar"] [data-testid="stAlert"] * {
    color: #064E3B !important;
}

[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
    color: #CBD5E1 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 8px 0;
}

.hero {
    background: linear-gradient(
        120deg, #0B192F, #173B5C
    );
    border-radius: 20px;
    padding: 32px;
    color: white;
    margin-bottom: 24px;
    border-bottom: 4px solid #2DD4BF;
}

.hero h1 {
    color: white !important;
    font-size: 36px;
    margin: 0;
}

.hero p {
    color: #CBD5E1;
    font-size: 15px;
    margin-top: 12px;
}

.eyebrow {
    color: #5EEAD4;
    font-size: 11px;
    letter-spacing: 3px;
    font-weight: 700;
    margin-bottom: 12px;
}

.metric-card {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 22px;
    min-height: 145px;
    box-shadow: 0 4px 16px rgba(15,23,42,.04);
}

.metric-label {
    color: #64748B;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
}

.metric-value {
    font-size: 34px;
    font-weight: 800;
    margin: 10px 0;
}

.metric-detail {
    color: #64748B;
    font-size: 12px;
}

.section-title {
    color: #0F172A;
    font-size: 22px;
    font-weight: 700;
    margin: 24px 0 14px 0;
}

.decision-card {
    background: white;
    border-radius: 16px;
    padding: 24px;
    border: 1px solid #E2E8F0;
    margin: 12px 0;
}

.stButton > button {
    background: #0B192F;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 12px 24px;
    font-weight: 600;
}

.stButton > button:hover {
    background: #0D9488;
    color: white;
    border: none;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 16px;
}

[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

[data-testid="stExpander"] {
    background: white;
    border-radius: 12px;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 15px;
}

.stTabs [data-baseweb="tab"] {
    font-weight: 600;
}

.footer {
    text-align: center;
    color: #64748B;
    font-size: 12px;
    margin-top: 50px;
    padding: 20px;
    border-top: 1px solid #E2E8F0;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# SESSION STATE
# ==================================================

if "results" not in st.session_state:
    st.session_state.results = {}

if "selected_result" not in st.session_state:
    st.session_state.selected_result = None


# ==================================================
# API FUNCTIONS
# ==================================================

def api_get(endpoint):

    response = requests.get(
        API_URL + endpoint,
        timeout=10
    )

    response.raise_for_status()

    return response.json()


def api_post(endpoint, payload=None):

    response = requests.post(
        API_URL + endpoint,
        json=payload,
        timeout=300
    )

    response.raise_for_status()

    return response.json()


def save_result(result):

    if (
        result.get("status") == "success"
        and result.get("decision")
    ):

        claim_id = result["decision"]["claim_id"]

        st.session_state.results[claim_id] = result
        st.session_state.selected_result = claim_id

        return True

    return False


def results_dataframe():

    rows = []

    for result in st.session_state.results.values():

        decision = result["decision"]

        rows.append({
            "Claim ID": decision["claim_id"],
            "Decision": decision["decision"],
            "Route": decision["route"],
            "Fraud Score": decision["fraud_score"],
            "Risk": decision.get("fraud_risk", "unknown"),
            "Amount EUR": decision.get(
                "eligible_amount_eur"
            ),
            "Confidence": decision["confidence"],
            "Latency": result.get(
                "latency_seconds", 0
            ),
            "Errors": len(result.get("errors", []))
        })

    return pd.DataFrame(rows)


# ==================================================
# UI COMPONENTS
# ==================================================

def hero(title, subtitle):

    st.markdown(
        f"""
        <div class="hero">
            <div class="eyebrow">
                TwinAi / INTELLIGENCE CENTER
            </div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def metric_card(label, value, detail, color=NAVY):

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">
                {html.escape(str(label))}
            </div>
            <div class="metric-value"
                 style="color:{color}">
                {html.escape(str(value))}
            </div>
            <div class="metric-detail">
                {html.escape(str(detail))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def section(title):

    st.markdown(
        f'<div class="section-title">'
        f'{html.escape(title)}</div>',
        unsafe_allow_html=True
    )


def style_chart(fig):

    fig.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(
            family="Arial",
            color=NAVY
        ),
        margin=dict(
            l=25, r=25, t=55, b=25
        ),
        legend_title_text="",
        height=370
    )

    return fig


def fraud_gauge(score):

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score * 100,
        number={"suffix": " / 100"},
        title={"text": "Fraud Risk Score"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": NAVY},
            "steps": [
                {
                    "range": [0, 40],
                    "color": "#D1FAE5"
                },
                {
                    "range": [40, 70],
                    "color": "#FEF3C7"
                },
                {
                    "range": [70, 100],
                    "color": "#FECACA"
                }
            ],
            "threshold": {
                "line": {
                    "color": RED,
                    "width": 4
                },
                "value": 70
            }
        }
    ))

    fig.update_layout(
        height=300,
        paper_bgcolor="white",
        font={"color": NAVY},
        margin=dict(
            l=30, r=30, t=60, b=20
        )
    )

    return fig


# ==================================================
# BACKEND CONNECTION
# ==================================================

try:

    api_get("/health")
    backend_online = True

except requests.RequestException:

    backend_online = False


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown("""
    <div style="padding:15px 0 25px 0">
        <div style="font-size:40px">🛡️</div>
        <div style="font-size:30px;font-weight:800">
            TwinAi
        </div>
        <div style="font-size:11px;letter-spacing:2px">
            CLAIMS INTELLIGENCE
        </div>
    </div>
    """, unsafe_allow_html=True)

    if backend_online:
        st.success("Backend connected")
    else:
        st.error("Backend offline")

    st.divider()

    page = st.radio(
        "WORKSPACE",
        [
            "🏠 Overview",
            "📋 Claims Analysis",
            "➕ New Claim",
            "🔍 Evidence Explorer",
            "🛡️ Fraud Monitoring",
            "📜 Audit Trail",
            "📊 Evaluation",
            "⚙️ Architecture"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("**TECHNOLOGY STACK**")
    st.caption("Gemini Vision")
    st.caption("Contract RAG")
    st.caption("Multi-Agent Architecture")
    st.caption("FastAPI · Streamlit")

    st.divider()

    st.markdown("**AXA HackShield 2026**")
    st.caption("Graduate Hackathon")
    st.caption("Team: TwinAi")


# ==================================================
# OVERVIEW
# ==================================================

if page == "🏠 Overview":

    hero(
        "Claims Intelligence Center",
        "AI-powered insurance assessment, "
        "fraud detection and explainable decisions."
    )

    df = results_dataframe()

    total = len(df)

    automatic_rate = (
        (df["Route"] == "automatic").mean() * 100
        if total else 0
    )

    average_latency = (
        df["Latency"].mean()
        if total else 0
    )

    high_risk = (
        (df["Risk"] == "high").sum()
        if total else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "CLAIMS PROCESSED",
            total,
            "Current session",
            BLUE
        )

    with c2:
        metric_card(
            "AUTOMATION RATE",
            f"{automatic_rate:.0f}%" if total else "—",
            "Automatic decisions",
            GREEN
        )

    with c3:
        metric_card(
            "AVERAGE LATENCY",
            f"{average_latency:.2f}s" if total else "—",
            "End-to-end processing",
            TEAL
        )

    with c4:
        metric_card(
            "HIGH RISK CLAIMS",
            high_risk,
            "Investigation candidates",
            RED
        )

    section("Portfolio Analysis")

    if st.button(
        "Run complete portfolio analysis",
        disabled=not backend_online,
        use_container_width=True
    ):

        with st.spinner(
            "Multi-agent pipeline processing..."
        ):

            try:

                batch = api_post("/analyze-all")

                failures = []

                for result in batch["results"]:

                    if not save_result(result):
                        failures.append(result)

                if failures:

                    st.warning(
                        f"{len(failures)} cases "
                        "failed or were rejected."
                    )

                    st.json(failures)

                else:

                    st.rerun(
                    
                    )

            except Exception as exc:

                st.error(str(exc))

    df = results_dataframe()

    if not df.empty:

        left, right = st.columns(2)

        with left:

            counts = (
                df["Route"]
                .value_counts()
                .reset_index()
            )

            counts.columns = ["Route", "Claims"]

            fig = px.pie(
                counts,
                names="Route",
                values="Claims",
                hole=0.68,
                color="Route",
                color_discrete_map=COLORS,
                title="Decision Routing"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

        with right:

            fig = px.bar(
                df,
                x="Claim ID",
                y="Latency",
                color="Route",
                color_discrete_map=COLORS,
                title="Processing Latency",
                text_auto=".3f"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

        section("Recent Claims")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Run the portfolio analysis to populate "
            "your live dashboard."
        )

    section("Platform Capabilities")

    a, b, c = st.columns(3)

    with a:
        st.info(
            "**Multimodal Intelligence**\n\n"
            "Form, document and vehicle image analysis."
        )

    with b:
        st.info(
            "**Explainable Decisions**\n\n"
            "Contract clauses and traceable evidence."
        )

    with c:
        st.info(
            "**Human-in-the-loop**\n\n"
            "Uncertain claims routed to human experts."
        )


# ==================================================
# CLAIMS ANALYSIS
# ==================================================

elif page == "📋 Claims Analysis":

    hero(
        "Intelligent Claim Assessment",
        "Analyze individual claims through the "
        "TwinAi multi-agent pipeline."
    )

    if not backend_online:

        st.error("Start the FastAPI backend first.")

    else:

        try:

            claims = api_get("/claims")["claims"]

        except Exception as exc:

            st.error(str(exc))
            st.stop()

        claims_map = {
            c["claim_id"]: c for c in claims
        }

        claim_id = st.selectbox(
            "Select an insurance claim",
            list(claims_map)
        )

        claim = claims_map[claim_id]

        incident = claim.get("incident", {})

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Incident Type",
            incident.get("type", "Unknown")
        )

        c2.metric(
            "Incident Date",
            incident.get("date", "Unknown")
        )

        c3.metric(
            "Declared Amount",
            f"€{claim.get('estimated_amount_eur', 0):,.2f}"
        )

        st.info(
            incident.get(
                "description",
                "No description available"
            )
        )

        section("Supporting Documents")

        attachments = claim.get("attachments", [])

        if attachments:

            cols = st.columns(
                min(len(attachments), 3)
            )

            for i, attachment in enumerate(attachments):

                path = (
                    SYNTHETIC_DIR / attachment
                ).resolve()

                if not path.is_relative_to(
                    DATA_DIR.resolve()
                ):
                    continue

                with cols[i % len(cols)]:

                    st.caption(path.name)

                    if not path.is_file():

                        st.warning("File unavailable")

                    elif path.suffix.lower() == ".svg":

                        with fitz.open(str(path)) as doc:

                            image = (
                                doc[0]
                                .get_pixmap()
                                .tobytes("png")
                            )

                        st.image(
                            image,
                            use_container_width=True
                        )

                    elif path.suffix.lower() in [
                        ".jpg", ".jpeg", ".png", ".webp"
                    ]:

                        st.image(
                            str(path),
                            use_container_width=True
                        )

                    elif path.suffix.lower() == ".txt":

                        st.code(
                            path.read_text(
                                encoding="utf-8"
                            ),
                            language="text"
                        )

                    else:

                        st.download_button(
                            "Download document",
                            path.read_bytes(),
                            file_name=path.name
                        )

        use_vision = st.toggle(
            "Enable Gemini Vision",
            value=True
        )

        if st.button(
            "Launch AI Assessment",
            use_container_width=True
        ):

            with st.spinner(
                "Analyzing evidence and contract..."
            ):

                try:

                    result = api_post(
                        "/analyze",
                        {
                            "claim_id": claim_id,
                            "use_vision": use_vision
                        }
                    )

                    if save_result(result):

                        st.success(
                            "Assessment completed."
                        )

                    else:

                        st.warning(
                            "Analysis rejected. "
                            "Human review required."
                        )

                        st.json(result)

                except Exception as exc:

                    st.error(str(exc))

        result = st.session_state.results.get(
            claim_id
        )

        if result:

            decision = result["decision"]

            section("AI Decision Report")

            color = COLORS.get(
                decision["route"], NAVY
            )

            label = DECISION_LABELS.get(
                decision["decision"],
                decision["decision"]
            )

            route = ROUTE_LABELS.get(
                decision["route"],
                decision["route"]
            )

            st.markdown(
                f"""
                <div class="decision-card"
                     style="border-left:6px solid {color}">
                    <div class="metric-label">
                        FINAL COVERAGE DECISION
                    </div>
                    <h1 style="color:{color}">
                        {html.escape(label)}
                    </h1>
                    <p>{html.escape(route)}</p>
                    <p>
                        {html.escape(decision['explanation'])}
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

            amount = decision.get(
                "eligible_amount_eur"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Eligible Amount",
                f"€{amount:,.2f}"
                if amount is not None
                else "Pending"
            )

            c2.metric(
                "Decision Confidence",
                f"{decision['confidence']:.0%}"
            )

            c3.metric(
                "Processing Time",
                f"{result['latency_seconds']:.3f}s"
            )

            left, right = st.columns(2)

            with left:

                st.plotly_chart(
                    fraud_gauge(
                        decision["fraud_score"]
                    ),
                    use_container_width=True
                )

            with right:

                section("Risk Signals")

                if decision["fraud_signals"]:

                    for signal in decision[
                        "fraud_signals"
                    ]:

                        st.warning(signal)

                else:

                    st.success(
                        "No scored fraud signals."
                    )

                if decision["needs_human_review"]:

                    st.warning(
                        "Human intervention required."
                    )

                if result.get("errors"):

                    st.error(
                        "Technical degradation detected."
                    )

                    st.json(result["errors"])

            section("Evidence & Traceability")

            store = result["evidence_store"]

            evidence_map = {
                e["evidence_id"]: e
                for e in store["evidences"]
            }

            for citation in decision["citations"]:

                evidence = evidence_map.get(citation)

                if evidence:

                    with st.expander(citation):

                        st.write(evidence["claim"])

                        st.caption(
                            evidence.get(
                                "source_ref", ""
                            )
                        )

            with st.expander("Consistency checks"):

                st.json(store["consistency"])

            with st.expander("Full JSON response"):

                st.json(result)

            st.download_button(
                "Download Assessment Report (JSON)",
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                ),
                file_name=f"{claim_id}-assessment.json",
                mime="application/json"
            )


# ==================================================
# EVIDENCE EXPLORER
# ==================================================
# ==================================================
# NEW CLAIM SUBMISSION
# ==================================================

elif page == "âž• New Claim":

    hero(
        "New Insurance Claim",
        "Submit a new claim for intelligent multimodal "
        "assessment and explainable decision-making."
    )

    if not backend_online:
        st.error("Start the FastAPI backend first.")
        st.stop()

    try:
        policies = api_get("/policies")["policies"]

    except Exception as exc:
        st.error(str(exc))
        st.stop()

    policies_map = {
        p["policy_id"]: p for p in policies
    }

    st.info(
        "Demonstration environment: "
        "use synthetic data only."
    )

    with st.form("new_claim_form"):

        section("01 — Insurance Policy")

        policy_id = st.selectbox(
            "Select insurance policy",
            list(policies_map)
        )

        section("02 — Incident Information")

        c1, c2 = st.columns(2)

        with c1:

            incident_type = st.selectbox(
                "Incident type",
                [
                    "collision",
                    "mechanical_failure",
                    "theft",
                    "glass"
                ]
            )

            estimated_amount = st.number_input(
                "Estimated repair amount (€)",
                min_value=0.0,
                max_value=10000000.0,
                value=1850.0,
                step=50.0
            )

        with c2:

            incident_date = st.date_input(
                "Incident date"
            )

            st.text_input(
                "Reported by",
                value="Policyholder",
                disabled=True
            )

        description = st.text_area(
            "Incident description",
            placeholder=(
                "Describe the circumstances "
                "and visible vehicle damage..."
            ),
            height=130,
            max_chars=5000
        )

        section("03 — Supporting Evidence")

        left, right = st.columns(2)

        with left:

            st.markdown("**Vehicle Images**")

            images = st.file_uploader(
                "Upload vehicle damage images",
                type=["png", "jpg", "jpeg", "webp"],
                accept_multiple_files=True
            )

        with right:

            st.markdown("**Repair Estimate**")

            documents = st.file_uploader(
                "Upload repair documents",
                type=["pdf", "txt"],
                accept_multiple_files=True
            )

        use_vision = st.checkbox(
            "Enable Gemini Vision analysis",
            value=True
        )

        submitted = st.form_submit_button(
            "Launch Intelligent Assessment",
            use_container_width=True
        )

    if submitted:

        uploads = images + documents

        if not description.strip():

            st.warning(
                "Please provide an incident description."
            )

        elif len(uploads) > 6:

            st.error(
                "Maximum 6 attachments allowed."
            )

        elif any(
            f.size > 10 * 1024 * 1024
            for f in uploads
        ):

            st.error(
                "Maximum file size: 10 MB."
            )

        else:

            files = [
                (
                    "files",
                    (
                        f.name,
                        f.getvalue(),
                        f.type or "application/octet-stream"
                    )
                )
                for f in uploads
            ]

            payload = {
                "policy_id": policy_id,
                "incident_type": incident_type,
                "incident_date": incident_date.isoformat(),
                "description": description.strip(),
                "estimated_amount_eur": estimated_amount,
                "use_vision": str(use_vision).lower()
            }

            st.session_state.pop(
                "new_claim_result", None
            )

            with st.spinner(
                "TwinAi is analyzing your claim..."
            ):

                try:

                    response = requests.post(
                        API_URL + "/analyze-new",
                        data=payload,
                        files=files,
                        timeout=300
                    )

                    response.raise_for_status()

                    result = response.json()

                    if save_result(result):

                        st.session_state.new_claim_result = (
                            result
                        )

                        st.success(
                            "Claim successfully analyzed."
                        )

                    else:

                        st.warning(
                            "Analysis rejected. "
                            "Human review required."
                        )

                        st.json(result)

                except requests.RequestException as exc:

                    st.error(
                        f"Analysis failed: {exc}"
                    )

    result = st.session_state.get(
        "new_claim_result"
    )

    if result:

        decision = result["decision"]
        store = result["evidence_store"]

        section("04 — Intelligent Assessment Report")

        color = COLORS.get(
            decision["route"], NAVY
        )

        label = DECISION_LABELS.get(
            decision["decision"],
            decision["decision"]
        )

        route = ROUTE_LABELS.get(
            decision["route"],
            decision["route"]
        )

        st.markdown(
            f"""
            <div class="decision-card"
                 style="border-left:6px solid {color}">
                <div class="metric-label">
                    {html.escape(decision['claim_id'])}
                </div>
                <h1 style="color:{color}">
                    {html.escape(label)}
                </h1>
                <p>{html.escape(route)}</p>
                <p>
                    {html.escape(decision['explanation'])}
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        amount = decision.get(
            "eligible_amount_eur"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Eligible Amount",
            f"€{amount:,.2f}"
            if amount is not None
            else "Pending"
        )

        c2.metric(
            "Confidence",
            f"{decision['confidence']:.0%}"
        )

        c3.metric(
            "Processing Time",
            f"{result['latency_seconds']:.3f}s"
        )

        c4.metric(
            "Evidence Items",
            len(store["evidences"])
        )

        left, right = st.columns(2)

        with left:

            st.plotly_chart(
                fraud_gauge(
                    decision["fraud_score"]
                ),
                use_container_width=True
            )

        with right:

            section("Risk Assessment")

            st.metric(
                "Risk Classification",
                decision.get(
                    "fraud_risk", "unknown"
                ).upper()
            )

            if decision["fraud_signals"]:

                for signal in decision["fraud_signals"]:
                    st.warning(signal)

            else:

                st.info(
                    "No scored fraud signals detected."
                )

            if decision["needs_human_review"]:

                st.warning(
                    "Human intervention required."
                )

            else:

                st.success(
                    "Automatic decision generated."
                )

            if result.get("errors"):
                st.error("Technical degradation detected.")
                st.json(result["errors"])

        section("05 — Evidence & Explainability")

        tab1, tab2, tab3 = st.tabs([
            "Decision Evidence",
            "Consistency Checks",
            "Technical Details"
        ])

        with tab1:

            evidence_map = {
                e["evidence_id"]: e
                for e in store["evidences"]
            }

            for citation in decision["citations"]:

                evidence = evidence_map.get(citation)

                if evidence:

                    with st.expander(citation):

                        st.write(evidence["claim"])

                        st.caption(
                            evidence.get("source_ref", "")
                        )

                        st.progress(
                            float(evidence["confidence"])
                        )

        with tab2:

            st.json(store["consistency"])

        with tab3:

            st.json(result)

        st.download_button(
            "Download Complete Assessment",
            json.dumps(
                result,
                indent=2,
                ensure_ascii=False
            ),
            file_name=(
                decision["claim_id"] + "-report.json"
            ),
            mime="application/json",
            use_container_width=True
        )
        st.download_button(
            label="Download Decision PDF",
            data=LetterGenerator().generate(result),
            file_name=decision["claim_id"] + "-decision.pdf",
            mime="application/pdf",
            use_container_width=True,
            key="new_claim_pdf"
        )
elif page == "🔍 Evidence Explorer":

    hero(
        "Evidence Intelligence",
        "Explore extracted evidence and "
        "contractual references."
    )

    if not st.session_state.results:

        st.info("Analyze a claim first.")

    else:

        claim_id = st.selectbox(
            "Select processed claim",
            list(st.session_state.results)
        )

        result = st.session_state.results[claim_id]

        store = result["evidence_store"]

        evidences = store["evidences"]

        sources = sorted({
            e["source_type"] for e in evidences
        })

        c1, c2, c3 = st.columns(3)

        c1.metric("Evidence Items", len(evidences))
        c2.metric("Source Types", len(sources))

        c3.metric(
            "Schema Validation",
            "Valid"
            if result["validation"]["valid"]
            else "Invalid"
        )

        selected_sources = st.multiselect(
            "Filter evidence sources",
            sources,
            default=sources
        )

        for evidence in evidences:

            if evidence["source_type"] not in selected_sources:
                continue

            with st.expander(
                f"{evidence['source_type'].upper()} | "
                f"{evidence['evidence_id']}"
            ):

                st.write(evidence["claim"])

                st.caption(
                    evidence.get("source_ref", "")
                )

                st.progress(
                    float(evidence["confidence"])
                )

                st.caption(
                    "Reported confidence: "
                    f"{evidence['confidence']:.0%}"
                )

                st.json(
                    evidence.get("attributes", {})
                )

        section("Evidence Distribution")

        evidence_df = pd.DataFrame(evidences)

        fig = px.histogram(
            evidence_df,
            x="source_type",
            color="source_type",
            title="Evidence by Source Type",
            color_discrete_sequence=[
                BLUE, TEAL, GREEN, ORANGE
            ]
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )


# ==================================================
# FRAUD MONITORING
# ==================================================

elif page == "🛡️ Fraud Monitoring":

    hero(
        "Fraud Risk Command Center",
        "Identify material contradictions "
        "and prioritize human investigations."
    )

    df = results_dataframe()

    if df.empty:

        st.info("Run claim analysis first.")

    else:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "High Risk",
            int((df["Risk"] == "high").sum())
        )

        c2.metric(
            "Human Review",
            int(
                (df["Route"] == "human_review").sum()
            )
        )

        c3.metric(
            "Fraud Review",
            int(
                (df["Route"] == "fraud_review").sum()
            )
        )

        fig = px.bar(
            df,
            x="Claim ID",
            y="Fraud Score",
            color="Route",
            color_discrete_map=COLORS,
            title="Portfolio Fraud Risk",
            text_auto=".2f"
        )

        fig.add_hline(
            y=0.70,
            line_dash="dash",
            line_color=RED,
            annotation_text="Fraud review threshold"
        )

        fig.update_yaxes(range=[0, 1])

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        section("Investigation Queue")

        queue = df[
            df["Route"] != "automatic"
        ].sort_values(
            "Fraud Score",
            ascending=False
        )

        st.dataframe(
            queue,
            use_container_width=True,
            hide_index=True
        )

        for claim_id in queue["Claim ID"]:

            decision = st.session_state.results[
                claim_id
            ]["decision"]

            with st.expander(
                f"{claim_id} — Risk details"
            ):

                st.write(decision["explanation"])

                for signal in decision[
                    "fraud_signals"
                ]:

                    st.warning(signal)

        st.info(
            "A fraud signal is not proof of fraud. "
            "Final investigation requires human review."
        )


# ==================================================
# EVALUATION
# ==================================================

elif page == "📊 Evaluation":

    hero(
        "AI Performance & Evaluation",
        "Measure decision accuracy, routing, "
        "traceability and processing performance."
    )

    expected_path = (
        SYNTHETIC_DIR / "expected-results.json"
    )

    try:

        expected = json.loads(
            expected_path.read_text(
                encoding="utf-8"
            )
        )

    except Exception as exc:

        st.error(
            f"Expected results unavailable: {exc}"
        )

        st.stop()

    rows = []

    for target in expected:

        claim_id = target["claim_id"]

        result = st.session_state.results.get(
            claim_id
        )

        if not result:
            continue

        decision = result["decision"]

        evidence_map = {
            e["evidence_id"]: e
            for e in result[
                "evidence_store"
            ]["evidences"]
        }

        cited_clauses = {
            evidence_map[c]
            .get("attributes", {})
            .get("clause_id")
            for c in decision["citations"]
            if c in evidence_map
        }

        required = set(
            target["required_citations"]
        )

        rows.append({
            "Claim ID": claim_id,
            "Expected Decision":
                target["coverage_decision"],
            "Actual Decision":
                decision["decision"],
            "Decision Match":
                decision["decision"]
                == target["coverage_decision"],
            "Route Match":
                decision["route"]
                == target["route"],
            "Risk Match":
                decision.get("fraud_risk")
                == target["fraud_risk"],
            "Required Clauses":
                required.issubset(cited_clauses),
            "Valid Citations":
                set(decision["citations"])
                .issubset(evidence_map),
            "Valid Schema":
                result["validation"]["valid"],
            "Latency":
                result["latency_seconds"]
        })

    evaluation = pd.DataFrame(rows)

    if evaluation.empty:

        st.info(
            "Run the portfolio analysis from Overview."
        )

    else:

        st.caption(
            f"Evaluation coverage: "
            f"{len(evaluation)}/{len(expected)} cases"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Decision Accuracy",
            f"{evaluation['Decision Match'].mean():.0%}"
        )

        c2.metric(
            "Routing Accuracy",
            f"{evaluation['Route Match'].mean():.0%}"
        )

        c3.metric(
            "Required Clauses",
            f"{evaluation['Required Clauses'].mean():.0%}"
        )

        c4.metric(
            "Average Latency",
            f"{evaluation['Latency'].mean():.3f}s"
        )

        section("Detailed Benchmark")

        st.dataframe(
            evaluation,
            use_container_width=True,
            hide_index=True
        )

        section("Quality Metrics")

        metrics = pd.DataFrame({
            "Metric": [
                "Decision Accuracy",
                "Routing Accuracy",
                "Risk Classification",
                "Required Clauses",
                "Valid Citations",
                "Schema Validation"
            ],
            "Score": [
                evaluation[col].mean() * 100
                for col in [
                    "Decision Match",
                    "Route Match",
                    "Risk Match",
                    "Required Clauses",
                    "Valid Citations",
                    "Valid Schema"
                ]
            ]
        })

        fig = px.bar(
            metrics,
            x="Score",
            y="Metric",
            orientation="h",
            text_auto=".0f",
            color_discrete_sequence=[TEAL]
        )

        fig.update_xaxes(range=[0, 105])

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.metric(
            "P95 Latency",
            f"{evaluation['Latency'].quantile(.95):.3f}s"
        )

        st.download_button(
            "Export Evaluation CSV",
            evaluation.to_csv(index=False),
            file_name="TwinAi-evaluation.csv",
            mime="text/csv"
        )

        st.warning(
            "These official synthetic scenarios were "
            "used during development. Independent "
            "validation is required before claiming "
            "generalization or production readiness."
        )


# ==================================================
# ARCHITECTURE
# ==================================================
elif page == "📜 Audit Trail":

    st.title("Audit & Governance Center")

    st.caption(
        "Decision traceability, operational monitoring "
        "and evidence-driven governance."
    )

    logs = Auditor().read_logs()

    if not logs:

        st.info(
            "No audit records available. "
            "Run a claim analysis first."
        )

    else:

        df = pd.DataFrame(logs)

        total = len(df)

        automatic = (
            df["route"] == "automatic"
        ).sum()

        review = (
            df["route"].isin(
                ["human_review", "fraud_review"]
            )
        ).sum()

        avg_latency = df["latency_seconds"].mean()

        # KPI

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Audit Records",
            total
        )

        c2.metric(
            "Automation Rate",
            f"{automatic / total * 100:.1f}%"
        )

        c3.metric(
            "Review Cases",
            int(review)
        )

        c4.metric(
            "Average Latency",
            f"{avg_latency:.3f}s"
        )

        st.divider()

        # Charts

        st.subheader("Operational Intelligence")

        c1, c2 = st.columns(2)

        with c1:

            route_counts = (
                df["route"]
                .value_counts()
                .rename_axis("Route")
                .reset_index(name="Count")
            )

            fig = px.pie(
                route_counts,
                names="Route",
                values="Count",
                hole=0.65,
                title="Decision Distribution",
                color="Route",
                color_discrete_map={
                    "automatic": "#059669",
                    "human_review": "#F59E0B",
                    "fraud_review": "#DC2626"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with c2:

            fig = px.bar(
                df,
                x="claim_id",
                y="latency_seconds",
                color="route",
                title="Processing Performance",
                labels={
                    "claim_id": "Claim",
                    "latency_seconds": "Seconds"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.divider()

        # Filters

        st.subheader("Audit History")

        c1, c2 = st.columns(2)

        with c1:

            selected_route = st.selectbox(
                "Filter by route",
                ["All"] + sorted(
                    df["route"].dropna().unique().tolist()
                )
            )

        with c2:

            search = st.text_input(
                "Search claim reference"
            )

        filtered = df.copy()

        if selected_route != "All":

            filtered = filtered[
                filtered["route"] == selected_route
            ]

        if search:

            filtered = filtered[
                filtered["claim_id"].str.contains(
                    search,
                    case=False,
                    regex=False,
                    na=False
                )
            ]

        columns = [
            "timestamp",
            "claim_id",
            "decision",
            "route",
            "fraud_score",
            "eligible_amount_eur",
            "confidence",
            "latency_seconds"
        ]

        st.dataframe(
            filtered[columns],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # Detailed audit

        st.subheader("Decision Traceability")

        if not filtered.empty:

            selected_audit = st.selectbox(
                "Select an audit record",
                filtered["audit_id"].tolist(),
                format_func=lambda audit_id: (
                    filtered.loc[
                        filtered["audit_id"] == audit_id,
                        "claim_id"
                    ].iloc[0]
                    + " | " + audit_id[:8]
                )
            )

            record = next(
                log for log in logs
                if log["audit_id"] == selected_audit
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Evidence Items",
                record.get("evidence_count", 0)
            )

            c2.metric(
                "Citations",
                len(record.get("citations", []))
            )

            c3.metric(
                "Agent Errors",
                len(record.get("errors", []))
            )

            st.markdown("#### Schema Validation")

            if record.get(
                "validation", {}
            ).get("valid"):

                st.success("Evidence schema validated")

            else:

                st.error("Evidence schema invalid")

            st.markdown("#### Integrity Fingerprint")

            st.code(
                record.get("integrity_hash", ""),
                language=None
            )

            st.caption(
                "Recorded SHA-256 fingerprint. "
                "Independent integrity verification required."
            )

            st.markdown("#### Agent Performance")

            timing_df = pd.DataFrame([
                {
                    "Agent": agent,
                    "Seconds": duration
                }
                for agent, duration in
                record.get("timings", {}).items()
            ])

            if not timing_df.empty:

                fig = px.bar(
                    timing_df,
                    x="Seconds",
                    y="Agent",
                    orientation="h",
                    title="Agent Execution Times",
                    color_discrete_sequence=["#0D9488"]
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            with st.expander("Referenced Evidence"):

                for citation in record.get(
                    "citations", []
                ):

                    st.code(citation, language=None)

            with st.expander("Complete Audit Record"):

                st.json(record)

        st.divider()

        # Export

        st.subheader("Compliance & Audit Export")

        c1, c2 = st.columns(2)

        with c1:

            st.download_button(
                "Export Audit CSV",
                data=filtered.to_csv(index=False),
                file_name="TwinAi-audit.csv",
                mime="text/csv",
                use_container_width=True
            )

        with c2:

            st.download_button(
                "Export Audit JSON",
                data=json.dumps(
                    filtered.to_dict("records"),
                    indent=2,
                    ensure_ascii=False
                ),
                file_name="TwinAi-audit.json",
                mime="application/json",
                use_container_width=True
            )
elif page == "⚙️ Architecture":

    hero(
        "Multi-Agent Architecture",
        "Modular, traceable and evidence-driven "
        "insurance intelligence."
    )

    st.graphviz_chart("""
    digraph TwinAi {

        rankdir=TB;
        bgcolor="transparent";

        node [
            shape=box,
            style="rounded,filled",
            fontname="Arial",
            color="#CBD5E1",
            fillcolor="#FFFFFF",
            fontcolor="#0B192F",
            margin="0.25,0.15"
        ];

        edge [
            color="#64748B",
            arrowsize=0.7
        ];

        Portal [
            label="Streamlit Portal",
            fillcolor="#D1FAE5"
        ];

        API [label="FastAPI REST API"];

        Orchestrator [
            label="Deterministic Orchestrator",
            fillcolor="#DBEAFE"
        ];

        Form [label="Form Agent"];
        PDF [label="Document Agent"];
        Vision [label="Gemini Vision + Cache"];
        RAG [label="Contract RAG"];

        Fraud [
            label="Fraud & Consistency Engine",
            fillcolor="#FEF3C7"
        ];

        Evidence [
            label="EvidenceStore + JSON Validator",
            fillcolor="#DBEAFE"
        ];

        Arbitrator [
            label="Decision Arbitrator",
            fillcolor="#D1FAE5"
        ];

        Auto [label="Automatic Decision"];
        Human [label="Human Review"];
        Review [label="Fraud Investigation"];

        Portal -> API;
        API -> Orchestrator;

        Orchestrator -> Form;
        Orchestrator -> PDF;
        Orchestrator -> Vision;
        Orchestrator -> RAG;

        Form -> Fraud;
        PDF -> Fraud;
        Vision -> Fraud;
        RAG -> Fraud;

        Fraud -> Evidence;
        Evidence -> Arbitrator;

        Arbitrator -> Auto;
        Arbitrator -> Human;
        Arbitrator -> Review;

        {rank=same; Form; PDF; Vision; RAG;}
        {rank=same; Auto; Human; Review;}
    }
    """)

    section("Technology Stack")

    stack = pd.DataFrame([
        ["Frontend", "Streamlit"],
        ["Backend", "FastAPI"],
        ["Vision", "Gemini 3.5 Flash Lite"],
        ["Document Extraction", "PyMuPDF"],
        ["Contract Retrieval", "TF-IDF + Cosine Similarity"],
        ["Validation", "JSON Schema"],
        ["Fraud Detection", "Rule-based Engine"],
        ["Caching", "SHA-256 Content Cache"],
        ["Visualization", "Plotly"]
    ], columns=["Component", "Technology"])

    st.dataframe(
        stack,
        hide_index=True,
        use_container_width=True
    )


# ==================================================
# FOOTER
# ==================================================

st.markdown("""
<div class="footer">
    <strong>TwinAi</strong> · Team TwinAi<br>
    AXA HackShield Graduate Hackathon 2026<br>
    Explainable AI · Evidence-driven decisions
</div>
""", unsafe_allow_html=True)