from copy import deepcopy

import pytest

from core.orchestrator import Orchestrator
from core.validator import validate_evidence_store
from decision.arbitrator import Arbitrator


@pytest.fixture(scope="module")
def valid_result():
    return Orchestrator().process_by_id("CLM-SYN-001")


@pytest.fixture
def store(valid_result):
    return deepcopy(valid_result["evidence_store"])


# 1. EvidenceStore valide
def test_valid_evidence_store(store):
    assert validate_evidence_store(store)["valid"]


# 2. Identifiant de preuve invalide
def test_invalid_evidence_id(store):
    store["evidences"][0]["evidence_id"] = "INVALID"

    assert not validate_evidence_store(store)["valid"]


# 3. Confiance supérieure à 100 %
def test_invalid_confidence(store):
    store["evidences"][0]["confidence"] = 1.5

    assert not validate_evidence_store(store)["valid"]


# 4. Confiance négative
def test_negative_confidence(store):
    store["evidences"][0]["confidence"] = -0.5

    assert not validate_evidence_store(store)["valid"]


# 5. Source non autorisée
def test_invalid_source_type(store):
    store["evidences"][0]["source_type"] = "unknown"

    assert not validate_evidence_store(store)["valid"]


# 6. Score de fraude invalide
def test_invalid_fraud_score(store):
    store["fraud"]["score"] = 2.0

    assert not validate_evidence_store(store)["valid"]


# 7. Champ obligatoire manquant
def test_missing_claim_id(store):
    del store["claim_id"]

    assert not validate_evidence_store(store)["valid"]


# 8. Vérification des citations
def test_citations_are_grounded(valid_result):
    evidence_ids = {
        e["evidence_id"]
        for e in valid_result["evidence_store"]["evidences"]
    }

    citations = valid_result["decision"]["citations"]

    assert citations
    assert set(citations).issubset(evidence_ids)


# 9. Risque élevé de fraude
def test_high_fraud_risk(store):
    store["fraud"]["score"] = 0.95
    store["fraud"]["signals"] = [
        "Contradiction majeure"
    ]

    store["consistency"]["status"] = "inconsistent"
    store["consistency"]["issues"] = [
        "Montants contradictoires"
    ]

    decision = Arbitrator().decide(store)

    assert decision["needs_human_review"] is True
    assert decision["route"] != "automatic"


# 10. Dossier ambigu
def test_ambiguous_claim(store):
    store["consistency"]["status"] = "ambiguous"
    store["consistency"]["issues"] = [
        "Preuve insuffisante"
    ]

    decision = Arbitrator().decide(store)

    assert decision["needs_human_review"] is True


# 11. Preuve visuelle manquante
def test_missing_visual_evidence(store):
    store["evidences"] = [
        e for e in store["evidences"]
        if e["source_type"] != "image"
    ]

    store["consistency"]["status"] = "ambiguous"
    store["consistency"]["issues"] = [
        "Preuve visuelle manquante"
    ]

    decision = Arbitrator().decide(store)

    assert decision["needs_human_review"] is True
    assert decision["route"] != "automatic"


# 12. Vérification du montant indemnisable
def test_deductible_calculation(valid_result):
    decision = valid_result["decision"]

    assert decision["decision"] == "covered"
    assert decision["eligible_amount_eur"] == 1550.0