import json
import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from core.config import SYNTHETIC_DIR
from core.orchestrator import Orchestrator


logger = logging.getLogger(__name__)

app = FastAPI(
    title="TwinAi",
    description=(
        "Plateforme intelligente multi-agents "
        "de gestion des sinistres automobiles. "
        "AXA HackShield Graduate Hackathon 2026."
    ),
    version="1.0.0"
)

orchestrator = Orchestrator()


class AnalysisRequest(BaseModel):

    claim_id: str
    use_vision: bool = True


# Page d'accueil

@app.get("/")
def home():

    return {
        "application": "TwinAi",
        "version": "1.0.0",
        "team": "TwinAi",
        "status": "running",
        "documentation": "/docs"
    }


# Verification du serveur

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "TwinAi API"
    }


# Liste des sinistres

@app.get("/claims")
def get_claims():

    claims = json.loads(
        (SYNTHETIC_DIR / "claims.json")
        .read_text(encoding="utf-8")
    )

    return {
        "total": len(claims),
        "claims": claims
    }


# Details d'un sinistre

@app.get("/claims/{claim_id}")
def get_claim(claim_id: str):

    claims = json.loads(
        (SYNTHETIC_DIR / "claims.json")
        .read_text(encoding="utf-8")
    )

    for claim in claims:

        if claim["claim_id"] == claim_id:
            return claim

    raise HTTPException(
        status_code=404,
        detail="Sinistre introuvable"
    )


# Liste des polices d'assurance

@app.get("/policies")
def get_policies():

    policies = json.loads(
        (SYNTHETIC_DIR / "policies.json")
        .read_text(encoding="utf-8")
    )

    return {
        "total": len(policies),
        "policies": policies
    }


# Analyse intelligente d'un sinistre

@app.post("/analyze")
def analyze(request: AnalysisRequest):

    get_claim(request.claim_id)

    try:

        result = orchestrator.process_by_id(
            request.claim_id,
            use_vision=request.use_vision
        )

        return result

    except Exception:

        logger.exception("Echec du pipeline")

        raise HTTPException(
            status_code=500,
            detail="Erreur interne du pipeline"
        )


# Analyse de tous les sinistres

@app.post("/analyze-all")
def analyze_all(use_vision: bool = True):

    claims = json.loads(
        (SYNTHETIC_DIR / "claims.json")
        .read_text(encoding="utf-8")
    )

    results = []

    for claim in claims:

        try:

            result = orchestrator.process_by_id(
                claim["claim_id"],
                use_vision=use_vision
            )

            results.append(result)

        except Exception:

            logger.exception("Echec du pipeline")

            results.append({
                "claim_id": claim["claim_id"],
                "status": "error",
                "needs_human_review": True,
                "error": "Erreur interne du pipeline"
            })

    return {
        "total": len(results),
        "results": results
    }
    # ==================================================
# NEW CLAIM SUBMISSION
# ==================================================

import os
import uuid

from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import File, Form, UploadFile
from core.config import DATA_DIR


@app.post("/analyze-new")
def analyze_new(
    policy_id: str = Form(...),
    incident_type: str = Form(...),
    incident_date: date = Form(...),
    description: str = Form(...),
    estimated_amount_eur: float = Form(..., ge=0, le=10000000),
    use_vision: bool = Form(True),
    files: list[UploadFile] = File(default=[])
):

    if incident_type not in [
        "collision",
        "mechanical_failure",
        "theft",
        "glass"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported incident type"
        )

    if not description.strip() or len(description) > 5000:
        raise HTTPException(
            status_code=400,
            detail="Invalid incident description"
        )

    policies = json.loads(
        (SYNTHETIC_DIR / "policies.json")
        .read_text(encoding="utf-8")
    )

    policy = next(
        (
            p for p in policies
            if p["policy_id"] == policy_id
        ),
        None
    )

    if policy is None:
        raise HTTPException(
            status_code=404,
            detail="Insurance policy not found"
        )

    if len(files) > 6:
        raise HTTPException(
            status_code=400,
            detail="Maximum 6 attachments"
        )

    claim_id = (
        "CLM-NEW-" + uuid.uuid4().hex[:12].upper()
    )

    allowed_extensions = {
        ".pdf", ".txt", ".png",
        ".jpg", ".jpeg", ".webp"
    }

    upload_root = DATA_DIR / "uploads"
    upload_root.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(
        dir=upload_root,
        prefix=claim_id + "-"
    ) as temp_dir:

        claim_dir = Path(temp_dir)
        attachments = []

        for index, file in enumerate(files):

            extension = Path(
                file.filename or ""
            ).suffix.lower()

            if extension not in allowed_extensions:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported file format"
                )

            content = file.file.read(
                10 * 1024 * 1024 + 1
            )

            if len(content) > 10 * 1024 * 1024:
                raise HTTPException(
                    status_code=413,
                    detail="Maximum 10 MB per file"
                )

            if not content:
                raise HTTPException(
                    status_code=400,
                    detail="Empty attachment"
                )

            safe_name = f"attachment-{index}{extension}"

            destination = claim_dir / safe_name
            destination.write_bytes(content)

            relative_path = os.path.relpath(
                destination,
                SYNTHETIC_DIR
            )

            attachments.append(relative_path)

        claim = {
            "claim_id": claim_id,
            "policy_id": policy_id,
            "reported_by": "policyholder",
            "incident": {
                "type": incident_type,
                "date": incident_date.isoformat(),
                "description": description.strip()
            },
            "estimated_amount_eur": estimated_amount_eur,
            "attachments": attachments
        }

        try:

            result = orchestrator.process(
                claim,
                policy,
                use_vision=use_vision
            )

            return result

        except Exception:

            logger.exception(
                "New claim processing failed"
            )

            raise HTTPException(
                status_code=500,
                detail="Claim processing failed"
            )