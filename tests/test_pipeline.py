import pytest

from core.orchestrator import Orchestrator
from core.validator import validate_evidence_store


@pytest.fixture(scope="module")
def orchestrator():
    return Orchestrator()


@pytest.fixture(scope="module")
def results(orchestrator):
    return {
        claim_id: orchestrator.process_by_id(claim_id)
        for claim_id in [
            "CLM-SYN-001",
            "CLM-SYN-002",
            "CLM-SYN-003",
            "CLM-SYN-004"
        ]
    }


def test_covered_claim(results):
    decision = results["CLM-SYN-001"]["decision"]

    assert decision["decision"] == "covered"
    assert decision["route"] == "automatic"
    assert decision["eligible_amount_eur"] == 1550.0


def test_missing_evidence(results):
    decision = results["CLM-SYN-002"]["decision"]

    assert decision["route"] == "human_review"
    assert decision["needs_human_review"] is True


def test_fraud_detection(results):
    decision = results["CLM-SYN-003"]["decision"]

    assert decision["route"] == "fraud_review"
    assert decision["fraud_score"] >= 0.7
    assert decision["needs_human_review"] is True


def test_excluded_claim(results):
    decision = results["CLM-SYN-004"]["decision"]

    assert decision["decision"] == "not_covered"
    assert decision["eligible_amount_eur"] == 0


def test_schema_validation(results):
    for result in results.values():
        assert result["status"] == "success"

        validation = validate_evidence_store(
            result["evidence_store"]
        )

        assert validation["valid"] is True


def test_citation_integrity(results):
    for result in results.values():

        evidence_ids = {
            evidence["evidence_id"]
            for evidence in
            result["evidence_store"]["evidences"]
        }

        citations = result["decision"]["citations"]

        assert len(citations) > 0
        assert set(citations).issubset(evidence_ids)


def test_unique_evidence_ids(results):
    for result in results.values():

        ids = [
            evidence["evidence_id"]
            for evidence in
            result["evidence_store"]["evidences"]
        ]

        assert len(ids) == len(set(ids))


def test_fraud_score_range(results):
    for result in results.values():
        score = result["decision"]["fraud_score"]

        assert 0 <= score <= 1


def test_confidence_range(results):
    for result in results.values():
        confidence = result["decision"]["confidence"]

        assert 0 <= confidence <= 1


def test_latency(results):
    for result in results.values():
        assert result["latency_seconds"] >= 0


def test_unknown_claim(orchestrator):
    with pytest.raises(ValueError):
        orchestrator.process_by_id("UNKNOWN-999")


def test_vision_disabled(orchestrator):
    result = orchestrator.process_by_id(
        "CLM-SYN-001",
        use_vision=False
    )

    assert result["decision"]["route"] != "automatic"
    assert result["decision"]["needs_human_review"] is True