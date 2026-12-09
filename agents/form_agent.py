class FormAgent:

    def analyze(self, claim: dict) -> list[dict]:

        evidences = []
        incident = claim.get("incident", {})

        fields = [
            ("incident-date", "incident_date",
             incident.get("date"), "/incident/date"),

            ("incident-type", "incident_type",
             incident.get("type"), "/incident/type"),

            ("description", "description",
             incident.get("description"), "/incident/description"),

            ("amount", "amount_eur",
             claim.get("estimated_amount_eur"),
             "/estimated_amount_eur"),

            ("policy-id", "policy_id",
             claim.get("policy_id"), "/policy_id"),

            ("reported-by", "reported_by",
             claim.get("reported_by"), "/reported_by")
        ]

        for evidence_id, attribute, value, path in fields:

            if value is None or value == "":
                continue

            evidences.append({
                "evidence_id": f"ev-form-{evidence_id}",
                "source_type": "form",
                "source_ref": f"claim.json#{path}",
                "claim": f"{attribute}: {value}",
                "confidence": 1.0,
                "attributes": {
                    attribute: value
                }
            })

        return evidences