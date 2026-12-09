from datetime import date
import math

from core.validator import validate_evidence_store
from core.config import FRAUD_THRESHOLD, REVIEW_THRESHOLD


class Arbitrator:

    def decide(self, store):

        validation = validate_evidence_store(store)

        if not validation["valid"]:

            raise ValueError(
                f"EvidenceStore invalide : {validation['errors']}"
            )

        evidences = store["evidences"]
        fraud = store["fraud"]
        consistency = store["consistency"]

        evidence_ids = [
            e["evidence_id"] for e in evidences
        ]

        if len(evidence_ids) != len(set(evidence_ids)):

            raise ValueError(
                "Identifiants de preuves dupliques"
            )

        citations = []

        def get_value(source, attribute):

            for e in evidences:

                if e["source_type"] == source:

                    attrs = e.get("attributes", {})

                    if attribute in attrs:

                        citations.append(e["evidence_id"])

                        return attrs[attribute]

            return None

        def cite_clause(clause_id):

            for e in evidences:

                if (
                    e["source_type"] == "contract"
                    and e.get("attributes", {}).get(
                        "clause_id"
                    ) == clause_id
                ):

                    citations.append(e["evidence_id"])

                    return True

            return False

        def valid_amount(value):

            return (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and value >= 0
            )

        incident_type = get_value("form", "incident_type")
        incident_date = get_value("form", "incident_date")
        description = get_value("form", "description")

        declared_policy = get_value("form", "policy_id")
        contract_policy = get_value("contract", "policy_id")

        coverage = get_value("contract", "coverage")
        deductible = get_value("contract", "deductible_eur")

        effective_from = get_value(
            "contract", "effective_from"
        )

        effective_to = get_value(
            "contract", "effective_to"
        )

        repair_amount = get_value("pdf", "amount_eur")

        fraud_score = fraud["score"]

        # Decision prudente par defaut

        decision = "undetermined"
        route = "human_review"
        eligible_amount = None
        confidence = 0.60

        explanation = "Informations insuffisantes."

        # 1. Verification de la police

        active_policy = False

        try:

            active_policy = (
                date.fromisoformat(effective_from)
                <= date.fromisoformat(incident_date)
                <= date.fromisoformat(effective_to)
            )

        except (ValueError, TypeError):

            pass

        valid_policy = (
            active_policy
            and declared_policy is not None
            and declared_policy == contract_policy
            and isinstance(coverage, list)
        )

        # 2. Risque de fraude eleve

        if fraud_score >= FRAUD_THRESHOLD:

            if incident_type == "collision":

                cite_clause("C-01")

            cite_clause("C-04")

            get_value("form", "amount_eur")
            get_value("pdf", "estimate_date")

            route = "fraud_review"

            explanation = (
                "Contradictions materielles necessitant "
                "une investigation humaine. "
                "Cela ne constitue pas une preuve de fraude."
            )

        # 3. Risque intermediaire

        elif fraud_score >= REVIEW_THRESHOLD:

            cite_clause("C-04")

            explanation = (
                "Risque necessitant une verification humaine."
            )

        # 4. Police invalide ou manquante

        elif not valid_policy:

            cite_clause("C-03")

            explanation = (
                "Police manquante, inactive ou incoherente."
            )

        # 5. Exclusion contractuelle

        elif incident_type == "mechanical_failure":

            has_clause = cite_clause("C-02")

            description_text = str(
                description or ""
            ).lower()

            no_collision = any(
                phrase in description_text
                for phrase in [
                    "without collision",
                    "without a collision",
                    "no collision",
                    "sans collision",
                    "sans choc"
                ]
            )

            remaining_issues = [
                issue
                for issue in consistency["issues"]
                if issue != (
                    "Devis de carrosserie hors perimetre "
                    "du sinistre mecanique declare"
                )
            ]

            if (
                has_clause
                and no_collision
                and "mechanical_failure" not in coverage
                and not remaining_issues
                and consistency["status"] != "inconsistent"
                and fraud_score == 0
            ):

                decision = "not_covered"
                route = "automatic"
                eligible_amount = 0.0
                confidence = 0.90

                explanation = (
                    "Panne mecanique sans collision "
                    "exclue de la garantie disponible."
                )

                if consistency["issues"]:

                    get_value("pdf", "zone")

                    explanation += (
                        " Le devis de carrosserie joint "
                        "est hors perimetre du sinistre."
                    )

            else:

                cite_clause("C-03")

                explanation = (
                    "Exclusion contractuelle a verifier "
                    "par un gestionnaire."
                )

        # 6. Preuves insuffisantes

        elif consistency["status"] != "consistent":

            cite_clause("C-03")

            explanation = (
                "Verification humaine necessaire : "
                + "; ".join(consistency["issues"])
            )

        # 7. Collision couverte

        elif incident_type == "collision":

            has_c01 = cite_clause("C-01")
            has_c05 = cite_clause("C-05")

            if (
                "collision_damage" in coverage
                and valid_amount(repair_amount)
                and valid_amount(deductible)
                and has_c01
                and has_c05
            ):

                decision = "covered"
                route = "automatic"

                eligible_amount = round(
                    max(0, repair_amount - deductible),
                    2
                )

                confidence = 0.90

                explanation = (
                    "Collision couverte par une police active. "
                    "Franchise deduite du montant du devis."
                )

                citations.extend(
                    e["evidence_id"]
                    for e in evidences
                    if e["source_type"] == "image"
                )

            else:

                cite_clause("C-03")

                explanation = (
                    "Conditions de couverture "
                    "insuffisamment confirmees."
                )

        # 8. Validation des citations

        citations = list(dict.fromkeys(citations))

        valid_ids = set(evidence_ids)

        if not set(citations).issubset(valid_ids):

            raise ValueError(
                "Citation de preuve invalide"
            )

        # 9. Classification du risque

        if fraud_score >= FRAUD_THRESHOLD:

            fraud_risk = "high"

        elif fraud_score >= REVIEW_THRESHOLD:

            fraud_risk = "medium"

        elif route == "human_review":

            fraud_risk = "unknown"

        else:

            fraud_risk = "low"

        # 10. Resultat final

        return {
            "claim_id": store["claim_id"],
            "decision": decision,
            "route": route,
            "fraud_score": fraud_score,
            "fraud_risk": fraud_risk,
            "fraud_signals": fraud["signals"],
            "eligible_amount_eur": eligible_amount,
            "citations": citations,
            "confidence": confidence,
            "needs_human_review": route != "automatic",
            "explanation": explanation
        }