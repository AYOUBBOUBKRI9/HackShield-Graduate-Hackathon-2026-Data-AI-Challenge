import re
from pathlib import Path
import pymupdf as fitz


class PDFAgent:

    def analyze(self, file_path: str) -> list[dict]:
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(path)

        if path.suffix.lower() == ".pdf":
            with fitz.open(path) as doc:
                text = "\n".join(page.get_text() for page in doc)
        elif path.suffix.lower() == ".txt":
            text = path.read_text(encoding="utf-8")
        else:
            raise ValueError("Format documentaire non supporté")

        evidences = []

        patterns = [
            (
                "estimate-amount",
                "amount_eur",
                r"Montant total TTC\s*:\s*([\d., ]+)\s*EUR"
            ),
            (
                "estimate-date",
                "estimate_date",
                r"Date du devis\s*:\s*(\d{4}-\d{2}-\d{2})"
            ),
            (
                "damage-zone",
                "zone",
                r"Zone\s*:\s*([^\r\n]+)"
            ),
            (
                "reference",
                "reference",
                r"Reference\s*:\s*([^\r\n]+)"
            )
        ]

        for evidence_id, attribute, pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)

            if not match:
                continue

            value = match.group(1).strip()

            if attribute == "amount_eur":
                value = float(value.replace(" ", "").replace(",", "."))

            evidences.append({
                "evidence_id": f"ev-pdf-{evidence_id}",
                "source_type": "pdf",
                "source_ref": f"{path.name}#{match.group(0)}",
                "claim": f"{attribute}: {value}",
                "confidence": 0.99,
                "attributes": {attribute: value}
            })

        return evidences