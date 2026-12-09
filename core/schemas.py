
from typing import Literal, Any
from pydantic import BaseModel, Field


class Evidence(BaseModel):
    evidence_id: str = Field(
        pattern=r"^ev-[a-z0-9-]+$"
    )

    source_type: Literal[
        "form", "image", "pdf", "audio", "contract"
    ]

    source_ref: str | None = None
    claim: str

    confidence: float = Field(ge=0, le=1)

    attributes: dict[str, Any] = Field(
        default_factory=dict
    )


class FraudAssessment(BaseModel):
    score: float = Field(default=0.0, ge=0, le=1)
    signals: list[str] = Field(default_factory=list)


class ConsistencyAssessment(BaseModel):
    status: Literal[
        "consistent", "ambiguous", "inconsistent"
    ] = "ambiguous"

    issues: list[str] = Field(default_factory=list)


class EvidenceStore(BaseModel):
    claim_id: str
    domain: Literal["auto"] = "auto"

    evidences: list[Evidence] = Field(
        default_factory=list
    )

    fraud: FraudAssessment = Field(
        default_factory=FraudAssessment
    )

    consistency: ConsistencyAssessment = Field(
        default_factory=ConsistencyAssessment
    )
