from datetime import date
import math


class FraudDetector:

    def analyze(self, evidences):

        signals = []
        issues = []
        score = 0.0
        contradiction = False

        def get_value(source, attribute):

            for evidence in evidences:

                if evidence["source_type"] == source:

                    attrs = evidence.get("attributes", {})

                    if attribute in attrs:
                        return attrs[attribute]

            return None

        def valid_amount(value):

            return (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and value >= 0
            )

        declared_amount = get_value("form", "amount_eur")
        repair_amount = get_value("pdf", "amount_eur")

        incident_date = get_value("form", "incident_date")
        estimate_date = get_value("pdf", "estimate_date")

        incident_type = get_value("form", "incident_type")
        description = get_value("form", "description")
        repair_zone = get_value("pdf", "zone")

        # 1. Validation des informations essentielles

        if not incident_date:
            issues.append("Date du sinistre manquante")
        else:
            try:
                date.fromisoformat(incident_date)
            except (ValueError, TypeError):
                issues.append("Date du sinistre invalide")

        if not incident_type:
            issues.append("Type du sinistre manquant")

        if not description:
            issues.append("Description du sinistre manquante")

        if not valid_amount(declared_amount):
            issues.append("Montant declare manquant ou invalide")

        # 2. Verification du perimetre du devis

        zone = str(repair_zone or "").lower()

        bodywork_terms = [
            "aile", "portiere", "portière",
            "pare-chocs", "carrosserie",
            "bumper", "door", "fender",
            "bodywork"
        ]

        mechanical_terms = [
            "moteur", "engine",
            "transmission", "gearbox",
            "boite", "boîte"
        ]

        bodywork = any(
            term in zone for term in bodywork_terms
        )

        mechanical = any(
            term in zone for term in mechanical_terms
        )

        out_of_scope = (
            incident_type == "mechanical_failure"
            and bodywork
            and not mechanical
        )

        if out_of_scope:

            issues.append(
                "Devis de carrosserie hors perimetre "
                "du sinistre mecanique declare"
            )

        # 3. Incoherence financiere

        if not out_of_scope:

            if (
                valid_amount(declared_amount)
                and valid_amount(repair_amount)
            ):

                difference = abs(
                    declared_amount - repair_amount
                )

                ratio = difference / max(
                    abs(repair_amount), 1
                )

                if ratio > 0.30:

                    score += 0.45
                    contradiction = True

                    message = (
                        f"Ecart financier de {difference:.2f} EUR "
                        "entre declaration et devis"
                    )

                    signals.append(message)
                    issues.append(message)

            # 4. Incoherence temporelle

            if incident_date and estimate_date:

                try:

                    incident = date.fromisoformat(
                        incident_date
                    )

                    estimate = date.fromisoformat(
                        estimate_date
                    )

                    if estimate < incident:

                        score += 0.40
                        contradiction = True

                        message = (
                            "Le devis precede "
                            "le sinistre declare"
                        )

                        signals.append(message)
                        issues.append(message)

                except (ValueError, TypeError):

                    issues.append("Date invalide")

        # 5. Verification des preuves de collision

        if incident_type == "collision":

            if not valid_amount(repair_amount):

                issues.append(
                    "Devis de reparation manquant ou invalide"
                )

            if not estimate_date:

                issues.append("Date du devis manquante")

            images = [
                e for e in evidences
                if e["source_type"] == "image"
            ]

            if not images:

                issues.append("Preuve visuelle manquante")

            elif any(
                e["confidence"] < 0.80
                for e in images
            ):

                issues.append("Analyse visuelle incertaine")

            elif all(
                str(
                    e.get("attributes", {}).get(
                        "severity", ""
                    )
                ).lower() in ["none", "no_damage", "aucun"]
                for e in images
            ):

                issues.append(
                    "Aucun dommage visible confirme"
                )

        # 6. Evaluation de la coherence globale

        if contradiction:

            status = "inconsistent"

        elif issues:

            status = "ambiguous"

        else:

            status = "consistent"

        return {
            "fraud": {
                "score": round(min(score, 1.0), 3),
                "signals": signals
            },
            "consistency": {
                "status": status,
                "issues": issues
            }
        }