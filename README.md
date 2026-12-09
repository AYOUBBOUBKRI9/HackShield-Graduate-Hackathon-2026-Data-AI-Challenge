
# TwinAi — Explainable Multimodal AI for Automobile Insurance Claims

> Multimodal AI for insurance claims assessment, explainable fraud risk detection and evidence-based decision-making.

**AXA HackShield Graduate Hackathon 2026**

**Team: TwinAi**

---

## 1. Project Overview

TwinAi is an intelligent insurance claims assessment platform designed to automate automotive claims processing while ensuring transparency, traceability and human oversight.

The platform combines multimodal artificial intelligence, contract retrieval, deterministic business rules and explainable fraud risk assessment.

Its objective is to accelerate claims processing without compromising decision reliability or governance.

## 2. Business Problem

Traditional insurance claims processing faces several challenges:

- Time-consuming manual document analysis.
- Inconsistent information across claim documents.
- Difficulty identifying suspicious claims.
- Limited explainability of automated decisions.
- High operational workload.
- Complex insurance contract interpretation.

TwinAi addresses these challenges through a unified, evidence-driven decision pipeline.

## 3. Key Features

- Multimodal claim analysis.
- Structured claim form extraction.
- PDF and text document analysis.
- Gemini-powered vehicle damage analysis.
- Contract retrieval using TF-IDF and cosine similarity.
- Explainable fraud risk scoring.
- Evidence-based decision engine.
- Automatic compensation calculation.
- Human review and fraud investigation routing.
- EvidenceStore schema validation.
- Evidence citation verification.
- Audit and governance dashboard.
- PDF decision letter generation.
- Interactive portfolio monitoring.
- Automated evaluation and robustness testing.
- Image analysis caching.

## 4. System Architecture

```mermaid
flowchart TD
    A[Insurance Claim] --> B[Deterministic Orchestrator]

    B --> C[Form Agent]
    B --> D[Document Agent]
    B --> E[Vision Agent - Gemini]
    B --> F[Contract Retrieval Agent]

    C --> G[EvidenceStore]
    D --> G
    E --> G
    F --> G

    G --> H[Fraud and Consistency Analysis]
    H --> I[Schema Validation]
    I --> J{Valid EvidenceStore?}

    J -->|No| K[Reject and Human Review]
    J -->|Yes| L[Decision Engine]

    L --> M[Automatic Decision]
    L --> N[Human Review]
    L --> O[Fraud Review]

    M --> P[Decision Letter and Audit]
    N --> P
    O --> P
```

The decision engine operates exclusively on structured and validated evidence rather than raw claim documents.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Backend | FastAPI |
| Frontend | Streamlit |
| Multimodal AI | Google Gemini |
| Contract retrieval | TF-IDF, Cosine Similarity |
| Machine learning utilities | Scikit-learn |
| Document processing | PyMuPDF |
| Image processing | Pillow |
| Data validation | Pydantic, JSON Schema |
| Data analysis | Pandas, NumPy |
| Visualization | Plotly |
| PDF generation | ReportLab |
| Automated testing | Pytest |
| Version control | Git, GitHub |

## 6. Project Structure

```text
TwinAi/
├── agents/
│   ├── form_agent.py
│   ├── pdf_agent.py
│   └── vision_agent.py
├── backend/
│   └── main.py
├── core/
│   ├── config.py
│   ├── schemas.py
│   ├── validator.py
│   ├── evidence_store.py
│   ├── orchestrator.py
│   └── auditor.py
├── decision/
│   ├── arbitrator.py
│   └── letter_generator.py
├── fraud/
│   └── fraud_detector.py
├── rag/
│   └── contract_agent.py
├── frontend/
│   └── app.py
├── contracts/
├── data/
├── results/
├── tests/
├── evaluate.py
├── evaluate_independent.py
├── requirements.txt
├── requirements-lock.txt
├── .env.example
└── README.md
```

## 7. Installation

Clone the submitted repository and open its root directory.

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

The requirements-lock.txt file records the package versions used in the development environment.

## 8. Environment Configuration

Create a local .env file based on .env.example.

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

A valid Gemini API key and internet access are required for uncached AI image analysis.

Never commit API keys or confidential information.

## 9. Running the Application

### Terminal 1 — Backend

```bash
python -m uvicorn backend.main:app --reload
```

API documentation:

http://localhost:8000/docs

### Terminal 2 — Frontend

```bash
python -m streamlit run frontend/app.py
```

Application:

http://localhost:8501

## 10. Application Modules

| Module | Description |
|---|---|
| Overview | Portfolio monitoring and operational KPIs |
| Claims Analysis | Analysis of predefined insurance claims |
| New Claim | Submission of new claims and attachments |
| Evidence Explorer | Inspection of structured evidence |
| Fraud Monitoring | Risk scores and suspicious signals |
| Audit Trail | Decision traceability and governance |
| Evaluation | Performance and evaluation metrics |
| Architecture | System architecture and processing workflow |

## 11. Decision Strategy

TwinAi supports three operational routes:

- Automatic: evidence supports an automated decision.
- Human Review: missing, ambiguous or insufficient evidence.
- Fraud Review: material contradictions require investigation.

Fraud scores are risk indicators, not proof of fraudulent behavior.

Eligible compensation is calculated using applicable contract clauses and deductibles.

## 12. Evaluation Results

### Official Development Benchmark

| Metric | Result |
|---|---:|
| Official synthetic scenarios | 4 |
| Successful scenarios | 4/4 |
| Decision accuracy | 100% |
| Routing accuracy | 100% |
| Fraud-review precision | 100% |
| Fraud-review recall | 100% |
| Fraud-review F1-score | 1.00 |
| Evidence citation ID validity | 100% |
| EvidenceStore schema validity | 100% |
| Automation rate | 50% |
| Human and fraud review rate | 50% |
| Agent errors | 0 |

### Additional Robustness Evaluation

| Metric | Result |
|---|---:|
| Additional synthetic scenarios | 12 |
| Scenario constraint pass rate | 100% |
| Evidence citation ID validity | 100% |
| Schema validity | 100% |
| Fraud-review F1-score | 1.00 |
| Automation rate | 25% |
| Review rate | 75% |

The additional scenarios include missing attachments, corrupted images, inconsistent amounts, contradictory dates, inactive policies and abnormal deductibles.

### Automated Tests

- Pipeline tests: 12 passed.
- Adversarial and validation tests: 12 passed.
- Total automated tests: 24 passed.

### Latency Benchmark

| Metric | Warm cache | Initially empty cache |
|---|---:|---:|
| Mean latency | 0.0278 s | 1.1795 s |
| P95 latency | 0.0370 s | 2.3795 s |

Observed mean latency improvement with caching: approximately 42x.

The initially empty cache benchmark may reuse images cached during the same execution.

Results are specific to the development environment and synthetic scenarios.

## 13. Running Tests and Evaluation

```bash
python -m pytest tests/ -v
```

Official benchmark:

```bash
python evaluate.py
```

Additional robustness scenarios:

```bash
python evaluate_independent.py
```

Evaluation outputs are available in the results directory.

## 14. Data Sources

TwinAi uses the synthetic automotive insurance claims, policies, contract clauses and demonstration attachments supplied by the hackathon organizers.

No real customer data is required.

The VehiDE dataset is recommended by the organizers but is not required to reproduce the current benchmark.

## 15. Security and Governance

- Local environment variables for API credentials.
- Structured evidence validation.
- Evidence citation ID verification.
- Deterministic decision rules.
- Human oversight for uncertain claims.
- Explicit handling of agent errors.
- Local audit records with integrity hashes.
- Exclusion of secrets, caches and runtime audit files from Git.

Audit hashes support integrity checking but do not constitute a tamper-proof audit infrastructure.

## 16. Business Value

TwinAi aims to deliver:

- Faster insurance claims processing.
- Reduced repetitive manual analysis.
- Improved decision consistency.
- Better prioritization of suspicious claims.
- Transparent compensation calculations.
- Stronger operational traceability.
- More effective allocation of human expertise.

These benefits represent expected business value rather than measured production outcomes.

## 17. Limitations

- Evaluation is based on a small synthetic dataset.
- Additional scenarios are derived from development cases.
- Fraud labels represent investigation routing, not confirmed fraud.
- Real-world generalization has not been established.
- Citation ID validity does not guarantee semantic correctness.
- Gemini availability and latency depend on external services.
- API token consumption and monetary cost have not yet been measured.
- Production-level security and scalability require further validation.

## 18. Future Improvements

- Evaluation on larger independent datasets.
- Advanced vehicle damage localization.
- Historical claims and fraud pattern analysis.
- Semantic contract embeddings.
- Calibrated confidence estimation.
- Production-grade authentication and authorization.
- Persistent database and tamper-evident audit infrastructure.
- API cost and token monitoring.
- Cloud deployment and scalability testing.

## 19. Hackathon Documentation

The original hackathon documentation is preserved in:

- [Original README](README_HACKATHON.md)
- [Challenge Brief](BRIEF.md)
- [Architecture Guidelines](ARCHITECTURE.md)
- [Evaluation Guidelines](EVALUATION.md)
- [Evaluator Guide](EVALUATOR_GUIDE.md)
- [Submission Guidelines](SUBMISSION.md)
- [Results Expectations](RESULTS_EXPECTATIONS.md)

## 20. Team

**TwinAi**

AXA HackShield Graduate Hackathon 2026

---

**TwinAi — Intelligent Claims. Explainable Decisions. Trusted Insurance.**
