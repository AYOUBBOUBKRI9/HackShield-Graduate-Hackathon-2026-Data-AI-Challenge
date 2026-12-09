import json
import time
import re
from core.auditor import Auditor
from pathlib import Path

from core.config import SYNTHETIC_DIR, DATA_DIR
from core.validator import validate_evidence_store

from agents.form_agent import FormAgent
from agents.pdf_agent import PDFAgent
from agents.vision_agent import VisionAgent
from rag.contract_agent import ContractAgent
from fraud.fraud_detector import FraudDetector
from decision.arbitrator import Arbitrator


class Orchestrator:

    def __init__(self):

        self.form_agent = FormAgent()
        self.pdf_agent = PDFAgent()
        self.vision_agent = VisionAgent()
        self.contract_agent = ContractAgent()
        self.fraud_detector = FraudDetector()
        self.arbitrator = Arbitrator()
        self.auditor = Auditor()

    def process(self, claim, policy, use_vision=True):

        start = time.perf_counter()

        evidences = []
        errors = []
        timings = {}

        def run_agent(name, function, *args):

            agent_start = time.perf_counter()

            try:
                result = function(*args)
                return result

            except Exception as exc:

                errors.append({
                    "agent": name,
                    "error_type": type(exc).__name__
                })

                return []

            finally:
                timings[name] = round(
                    time.perf_counter() - agent_start, 4
                )

        # 1. Analyse du formulaire
        evidences.extend(
            run_agent(
                "form_agent",
                self.form_agent.analyze,
                claim
            )
        )

        # 2. Analyse des pièces jointes
        for index, attachment in enumerate(
            claim.get("attachments", [])
        ):

            path = (SYNTHETIC_DIR / attachment).resolve()

            # Empêcher les accès hors du dossier data
            if not path.is_relative_to(DATA_DIR.resolve()):
                errors.append({
                    "agent": "attachment",
                    "error_type": "UnauthorizedPath"
                })
                continue

            suffix = path.suffix.lower()

            extracted = []

            if suffix in [".pdf", ".txt"]:

                extracted = run_agent(
                    f"pdf_agent_{index}",
                    self.pdf_agent.analyze,
                    str(path)
                )

            elif suffix in [
                ".svg", ".png", ".jpg",
                ".jpeg", ".webp"
            ]:

                if use_vision:
                    extracted = run_agent(
                        f"vision_agent_{index}",
                        self.vision_agent.analyze,
                        str(path)
                    )
                else:
                    errors.append({
                        "agent": "vision_agent",
                        "error_type": "VisionDisabled"
                    })

            else:
                errors.append({
                    "agent": "attachment",
                    "error_type": "UnsupportedFormat"
                })

            # Garantir des identifiants uniques
            for evidence in extracted:

                evidence_id = evidence["evidence_id"].lower()

                evidence_id = re.sub(
                    r"[^a-z0-9-]", "-", evidence_id
                )

                evidence["evidence_id"] = (
                    f"{evidence_id}-{index}"
                )

                evidences.append(evidence)

        # 3. Recherche contractuelle
        evidences.extend(
            run_agent(
                "contract_agent",
                self.contract_agent.analyze,
                claim,
                policy
            )
        )

        # 4. Détection des incohérences
        fraud_start = time.perf_counter()

        fraud_result = self.fraud_detector.analyze(
            evidences
        )

        timings["fraud_detector"] = round(
            time.perf_counter() - fraud_start, 4
        )

        if errors:

            fraud_result["consistency"]["issues"].extend(
                f"{e['agent']}: {e['error_type']}"
                for e in errors
            )

            if (
                fraud_result["consistency"]["status"]
                == "consistent"
            ):
                fraud_result["consistency"]["status"] = (
                    "ambiguous"
                )

        # 5. Construction de l'EvidenceStore
        store = {
            "claim_id": claim["claim_id"],
            "domain": "auto",
            "evidences": evidences,
            "fraud": fraud_result["fraud"],
            "consistency": fraud_result["consistency"]
        }

        # 6. Validation officielle
        validation = validate_evidence_store(store)

        if not validation["valid"]:

            return {
                "status": "rejected",
                "claim_id": claim["claim_id"],
                "needs_human_review": True,
                "validation": validation,
                "errors": errors
            }

        # 7. Décision finale
        decision_start = time.perf_counter()

        decision = self.arbitrator.decide(store)

        timings["arbitrator"] = round(
            time.perf_counter() - decision_start, 4
        )

        # Sécurité : pas de décision automatique
        # en cas d'échec d'un agent
        if errors and decision["route"] == "automatic":

            decision.update({
                "decision": "undetermined",
                "route": "human_review",
                "fraud_risk": "unknown",
                "eligible_amount_eur": None,
                "needs_human_review": True,
                "confidence": 0.0,
                "explanation": (
                    "Analyse incomplète : "
                    "vérification humaine nécessaire."
                )
            })

        # 8. Résultat complet
        result = {
            "status": "success",
            "evidence_store": store,
            "decision": decision,
            "validation": validation,
            "errors": errors,
            "timings": timings,
            "latency_seconds": round(
                time.perf_counter() - start, 4
            )
        }

        self.auditor.log(result)

        return result

    def process_by_id(self, claim_id, use_vision=True):

        claims = json.loads(
            (SYNTHETIC_DIR / "claims.json")
            .read_text(encoding="utf-8")
        )

        policies = json.loads(
            (SYNTHETIC_DIR / "policies.json")
            .read_text(encoding="utf-8")
        )

        claim = next(
            (
                c for c in claims
                if c["claim_id"] == claim_id
            ),
            None
        )

        if claim is None:
            raise ValueError("Sinistre introuvable")

        policy = next(
            (
                p for p in policies
                if p["policy_id"] == claim["policy_id"]
            ),
            None
        )

        return self.process(
            claim, policy, use_vision
        )