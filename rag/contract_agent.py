import re
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class ContractAgent:

    def __init__(self, contract_path=None):

        if contract_path is None:
            contract_path = (
                Path(__file__).resolve().parent.parent
                / "data"
                / "synthetic-dataset"
                / "contracts"
                / "auto-policy-synthetic.md"
            )

        self.path = Path(contract_path)

        text = self.path.read_text(encoding="utf-8")

        pattern = (
            r"^##\s+Clause\s+(C-\d+)\s*-\s*"
            r"([^\n]+)\n(.*?)(?=^##\s+|\Z)"
        )

        self.clauses = []

        for match in re.finditer(
            pattern, text, re.MULTILINE | re.DOTALL
        ):
            self.clauses.append({
                "id": match.group(1),
                "title": match.group(2).strip(),
                "text": match.group(3).strip()
            })

        if not self.clauses:
            raise ValueError("Aucune clause détectée")

        documents = [
            c["title"] + " " + c["text"]
            for c in self.clauses
        ]

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2)
        )

        self.matrix = self.vectorizer.fit_transform(documents)

    def retrieve(self, query, top_k=3):

        query_vector = self.vectorizer.transform([query])

        scores = cosine_similarity(
            query_vector, self.matrix
        )[0]

        indices = scores.argsort()[::-1][:top_k]

        return [
            {
                **self.clauses[i],
                "relevance": float(scores[i])
            }
            for i in indices
            if scores[i] > 0
        ]

    def analyze(self, claim, policy):

        incident = claim.get("incident", {})

        query = (
            f"{incident.get('type', '')} "
            f"{incident.get('description', '')} "
            "collision evidence fraud deductible "
            "mechanical failure"
        )

        clauses = self.retrieve(
            query, top_k=len(self.clauses)
        )

        evidences = []

        for clause in clauses:

            evidences.append({
                "evidence_id": (
                    f"ev-contract-{clause['id'].lower()}"
                ),
                "source_type": "contract",
                "source_ref": (
                    f"{self.path.name}#{clause['id']}"
                ),
                "claim": clause["text"],
                "confidence": 1.0,
                "attributes": {
                    "clause_id": clause["id"],
                    "title": clause["title"],
                    "relevance": clause["relevance"]
                }
            })

        if policy:
            evidences.append({
                "evidence_id": "ev-contract-policy",
                "source_type": "contract",
                "source_ref": (
                    f"policies.json#{policy['policy_id']}"
                ),
                "claim": "Informations de la police d'assurance",
                "confidence": 1.0,
                "attributes": {
                    "policy_id": policy["policy_id"],
                    "coverage": policy["coverage"],
                    "effective_from": policy["effective_from"],
                    "effective_to": policy["effective_to"],
                    "deductible_eur": policy["deductible_eur"]
                }
            })

        return evidences