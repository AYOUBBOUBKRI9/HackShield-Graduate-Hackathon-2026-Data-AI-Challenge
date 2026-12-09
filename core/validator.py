
import json
from jsonschema import Draft202012Validator

from core.config import SCHEMA_PATH


def validate_evidence_store(store: dict) -> dict:

    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)

    validator = Draft202012Validator(schema)

    errors = [
        f"{error.json_path}: {error.message}"
        for error in validator.iter_errors(store)
    ]

    evidence_ids = [
        evidence["evidence_id"]
        for evidence in store.get("evidences", [])
        if isinstance(evidence, dict)
        and "evidence_id" in evidence
    ]

    if len(evidence_ids) != len(set(evidence_ids)):
        errors.append("Duplicate evidence IDs detected.")

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


def validate_citations(
    citations: list[str],
    store: dict
) -> dict:

    valid_ids = {
        evidence["evidence_id"]
        for evidence in store.get("evidences", [])
    }

    invalid = [
        citation
        for citation in citations
        if citation not in valid_ids
    ]

    return {
        "valid": bool(citations) and not invalid,
        "invalid_citations": invalid
    }
