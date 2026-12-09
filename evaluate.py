import json
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from core.orchestrator import Orchestrator


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)


# Scénarios officiels utilisés pendant le développement
CASES = [
    {
        "claim_id": "CLM-SYN-001",
        "expected_decision": "covered",
        "expected_route": "automatic",
        "expected_fraud": 0
    },
    {
        "claim_id": "CLM-SYN-002",
        "expected_decision": "undetermined",
        "expected_route": "human_review",
        "expected_fraud": 0
    },
    {
        "claim_id": "CLM-SYN-003",
        "expected_decision": "undetermined",
        "expected_route": "fraud_review",
        "expected_fraud": 1
    },
    {
        "claim_id": "CLM-SYN-004",
        "expected_decision": "not_covered",
        "expected_route": "automatic",
        "expected_fraud": 0
    }
]


def evaluate():

    orchestrator = Orchestrator()
    records = []

    for case in CASES:

        claim_id = case["claim_id"]

        print(f"\nEvaluating {claim_id}...")

        try:

            result = orchestrator.process_by_id(
                claim_id,
                use_vision=True
            )

            decision = result["decision"]
            store = result["evidence_store"]

            evidence_ids = {
                e["evidence_id"]
                for e in store["evidences"]
            }

            citations = decision.get("citations", [])

            valid_citations = sum(
                citation in evidence_ids
                for citation in citations
            )

            predicted_decision = decision["decision"]
            predicted_route = decision["route"]

            predicted_fraud = int(
                predicted_route == "fraud_review"
            )

            record = {
                **case,

                "predicted_decision": predicted_decision,

                "predicted_route": predicted_route,

                "predicted_fraud": predicted_fraud,

                "fraud_score": decision["fraud_score"],

                "confidence": decision["confidence"],

                "eligible_amount_eur":
                    decision.get("eligible_amount_eur"),

                "needs_human_review":
                    decision["needs_human_review"],

                "decision_correct":
                    predicted_decision
                    == case["expected_decision"],

                "route_correct":
                    predicted_route
                    == case["expected_route"],

                "citation_count": len(citations),

                "valid_citation_count": valid_citations,

                "schema_valid":
                    result["validation"]["valid"],

                "evidence_count": len(store["evidences"]),

                "latency_seconds":
                    result["latency_seconds"],

                "agent_errors":
                    len(result.get("errors", [])),

                "status": result.get("status", "unknown")
            }

            records.append(record)

            print("Decision:", predicted_decision)
            print("Route:", predicted_route)
            print("Fraud score:", decision["fraud_score"])
            print("Latency:", record["latency_seconds"])

        except Exception as exc:

            records.append({
                **case,
                "status": "error",
                "error_type": type(exc).__name__,
                "decision_correct": False,
                "route_correct": False
            })

            print("ERROR:", type(exc).__name__)

    df = pd.DataFrame(records)

    successful = df[df["status"] == "success"]

    total = len(df)
    completed = len(successful)

    metrics = {
        "evaluation_type": "development_benchmark",
        "total_cases": total,
        "successful_cases": completed,
        "failed_cases": total - completed,

        "decision_accuracy": float(
            df["decision_correct"].mean()
        ),

        "routing_accuracy": float(
            df["route_correct"].mean()
        )
    }

    if completed:

        y_true = successful["expected_fraud"]
        y_pred = successful["predicted_fraud"]

        citation_count = int(
            successful["citation_count"].sum()
        )

        valid_count = int(
            successful["valid_citation_count"].sum()
        )

        metrics.update({

            "fraud_accuracy": float(
                accuracy_score(y_true, y_pred)
            ),

            "fraud_precision": float(
                precision_score(
                    y_true, y_pred, zero_division=0
                )
            ),

            "fraud_recall": float(
                recall_score(
                    y_true, y_pred, zero_division=0
                )
            ),

            "fraud_f1": float(
                f1_score(
                    y_true, y_pred, zero_division=0
                )
            ),

            "confusion_matrix": confusion_matrix(
                y_true,
                y_pred,
                labels=[0, 1]
            ).tolist(),

            "automation_rate": float(
                (
                    successful["predicted_route"]
                    == "automatic"
                ).mean()
            ),

            "human_review_rate": float(
                successful["needs_human_review"].mean()
            ),

            "citation_validity": (
                valid_count / citation_count
                if citation_count else None
            ),

            "schema_validity": float(
                successful["schema_valid"].mean()
            ),

            "average_latency_seconds": float(
                successful["latency_seconds"].mean()
            ),

            "p95_latency_seconds": float(
                np.percentile(
                    successful["latency_seconds"], 95
                )
            ),

            "total_agent_errors": int(
                successful["agent_errors"].sum()
            )
        })

    df.to_csv(
        RESULTS_DIR / "evaluation_results.csv",
        index=False,
        encoding="utf-8"
    )

    with open(
        RESULTS_DIR / "evaluation_metrics.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metrics,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 55)
    print("TwinAi - EVALUATION REPORT")
    print("=" * 55)

    print(json.dumps(metrics, indent=4))

    print("\nEvaluation files generated successfully.")


if __name__ == "__main__":
    evaluate()