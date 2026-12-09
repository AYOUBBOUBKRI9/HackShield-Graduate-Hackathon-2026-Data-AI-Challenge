from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


class LetterGenerator:

    def generate(self, result):

        decision = result["decision"]
        store = result["evidence_store"]

        buffer = BytesIO()

        navy = colors.HexColor("#0B192F")
        teal = colors.HexColor("#0D9488")
        gray = colors.HexColor("#64748B")

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )

        styles = getSampleStyleSheet()

        styles.add(ParagraphStyle(
            name="Brand",
            fontSize=26,
            leading=32,
            textColor=colors.white,
            fontName="Helvetica-Bold"
        ))

        styles.add(ParagraphStyle(
            name="BrandSubtitle",
            fontSize=10,
            leading=15,
            textColor=colors.white
        ))

        styles.add(ParagraphStyle(
            name="SectionTitle",
            fontSize=14,
            leading=20,
            textColor=navy,
            fontName="Helvetica-Bold",
            spaceBefore=15,
            spaceAfter=8
        ))

        styles["BodyText"].leading = 16

        def paragraph(value):
            return Paragraph(
                escape(str(value)),
                styles["BodyText"]
            )

        story = []

        # Professional header
        header = Table([
            [Paragraph("TwinAi", styles["Brand"])],
            [Paragraph(
                "CLAIMS INTELLIGENCE CENTER",
                styles["BrandSubtitle"]
            )]
        ], colWidths=[515])

        header.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), navy),
            ("LEFTPADDING", (0, 0), (-1, -1), 20),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
        ]))

        story.append(header)
        story.append(Spacer(1, 20))

        story.append(Paragraph(
            "Insurance Claim Assessment",
            styles["Title"]
        ))

        story.append(paragraph(
            "Reference: " + decision["claim_id"]
        ))

        story.append(paragraph(
            "Generated: " + datetime.now().strftime(
                "%d/%m/%Y %H:%M"
            )
        ))

        story.append(Paragraph(
            "01 - Decision Summary",
            styles["SectionTitle"]
        ))

        amount = decision.get("eligible_amount_eur")

        amount_text = (
            f"{amount:,.2f} EUR"
            if amount is not None
            else "Pending review"
        )

        rows = [
            ["Indicator", "Result"],
            ["Coverage decision",
             decision["decision"].upper()],
            ["Processing route",
             decision["route"].replace("_", " ").title()],
            ["Eligible amount", amount_text],
            ["Fraud risk",
             decision.get("fraud_risk", "unknown").upper()],
            ["Risk score",
             f"{decision['fraud_score']:.0%}"],
            ["Engine confidence",
             f"{decision['confidence']:.0%}"],
            ["Human review",
             "Required" if decision["needs_human_review"]
             else "Not required"],
            ["Processing time",
             f"{result.get('latency_seconds', 0):.3f} s"]
        ]

        table = Table(
            rows,
            colWidths=[240, 275]
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), teal),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.HexColor("#F1F5F9"),
                colors.white
            ]),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.3,
             colors.HexColor("#CBD5E1"))
        ]))

        story.append(table)

        story.append(Paragraph(
            "02 - Decision Explanation",
            styles["SectionTitle"]
        ))

        story.append(paragraph(
            decision["explanation"]
        ))

        story.append(Paragraph(
            "03 - Risk Signals",
            styles["SectionTitle"]
        ))

        signals = decision.get("fraud_signals", [])

        if signals:
            for signal in signals:
                story.append(paragraph("- " + signal))
        else:
            story.append(paragraph(
                "No scored fraud signals detected."
            ))

        story.append(paragraph(
            "Risk signals are not proof of fraud."
        ))

        story.append(Paragraph(
            "04 - Supporting Evidence",
            styles["SectionTitle"]
        ))

        evidence_map = {
            e["evidence_id"]: e
            for e in store["evidences"]
        }

        for citation in decision["citations"]:

            evidence = evidence_map.get(citation)

            if evidence:

                story.append(Paragraph(
                    "<b>" + escape(citation) + "</b>",
                    styles["BodyText"]
                ))

                story.append(paragraph(
                    evidence["claim"]
                ))

                story.append(paragraph(
                    "Source: " +
                    evidence.get("source_ref", "")
                ))

                story.append(Spacer(1, 8))

        story.append(Paragraph(
            "05 - Recommended Next Steps",
            styles["SectionTitle"]
        ))

        if decision["needs_human_review"]:

            recommendation = (
                "Forward this claim to a qualified "
                "insurance specialist for verification. "
                "No final settlement should be issued "
                "before the review is completed."
            )

        elif decision["decision"] == "covered":

            recommendation = (
                "Proceed with the proposed settlement "
                "subject to authorized insurer approval."
            )

        else:

            recommendation = (
                "Communicate the contractual exclusion "
                "and provide an opportunity for review."
            )

        story.append(paragraph(recommendation))

        story.append(Spacer(1, 20))

        story.append(paragraph(
            "DISCLAIMER: Synthetic demonstration only. "
            "This document is not a legally binding "
            "insurance decision. Confidence and risk "
            "scores are not calibrated probabilities."
        ))

        def footer(canvas, document):

            canvas.saveState()

            canvas.setStrokeColor(teal)
            canvas.line(40, 35, 555, 35)

            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(gray)

            canvas.drawString(
                40, 22,
                "TwinAi | AXA HackShield 2026 | Team TwinAi"
            )

            canvas.drawRightString(
                555, 22,
                f"Page {document.page}"
            )

            canvas.restoreState()

        doc.build(
            story,
            onFirstPage=footer,
            onLaterPages=footer
        )

        buffer.seek(0)

        return buffer.getvalue()