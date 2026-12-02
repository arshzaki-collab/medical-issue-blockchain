"""Professional clinical research diagnostic report PDF generator."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import get_settings
from app.models.entities import AIAnalysis, MedicalImage, MedicalRecord, Patient, User


def generate_record_pdf(
    record: MedicalRecord,
    patient: Patient,
    image: MedicalImage,
    analysis: AIAnalysis,
    doctor: User,
) -> Path:
    """Build and save a structured PDF diagnostic decision-support report."""
    settings = get_settings()
    reports_dir = settings.storage_path / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = reports_dir / f"{record.record_code}.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Diagnostic Report {record.record_code}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MedTitle",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "MedSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "MedSection",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#0F766E"),
        spaceBefore=10,
        spaceAfter=6,
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#92400E"),
        backColor=colors.HexColor("#FEF3C7"),
        borderPadding=8,
        leading=12,
    )
    body_style = ParagraphStyle(
        "MedBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )

    elements = []

    elements.append(Paragraph("MedChain AI-EHR — Diagnostic Decision-Support Report", title_style))
    elements.append(
        Paragraph(
            f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} | "
            f"Record Code: <b>{record.record_code}</b>",
            subtitle_style,
        )
    )
    elements.append(
        Paragraph(
            "<b>IMPORTANT ACADEMIC PROTOTYPE NOTICE:</b> This system is an academic research "
            "decision-support prototype, not a clinically validated diagnostic medical device. "
            "AI predictions and Grad-CAM heatmaps are model explanations only and must not be "
            "used as standalone clinical diagnoses.",
            disclaimer_style,
        )
    )
    elements.append(Spacer(1, 8))

    elements.append(Paragraph("1. Pseudonymous Patient & Scan Metadata", section_style))
    meta_rows = [
        ["Patient Pseudonymous ID", patient.pseudo_id, "Record UUID", str(record.id)],
        ["Sex / Blood Group", f"{patient.sex} / {patient.blood_group or 'N/A'}", "Scan Type", record.scan_type],
        ["Scan Date", record.scan_date.isoformat(), "Image Dimensions", f"{image.width} x {image.height} px"],
        ["Image SHA-256", image.sha256_hash[:24] + "...", "Reviewing Clinician", doctor.full_name],
    ]
    meta_table = Table(meta_rows, colWidths=[38 * mm, 52 * mm, 36 * mm, 52 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(meta_table)

    elements.append(Paragraph("2. Deep Learning Screening Output (AI-Generated)", section_style))
    ai_rows = [
        ["Model Architecture", analysis.architecture, "Model Version", record.model_version],
        ["AI Predicted Class", record.ai_prediction, "Model Confidence", f"{record.confidence_score * 100:.2f}%"],
        [
            "Class Probabilities",
            ", ".join(f"{k}: {v * 100:.2f}%" for k, v in analysis.probabilities_json.items()),
            "Inference Time",
            f"{analysis.inference_time_ms} ms",
        ],
    ]
    ai_table = Table(ai_rows, colWidths=[38 * mm, 52 * mm, 36 * mm, 52 * mm])
    ai_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F0FDFA")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F0FDFA")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#99F6E4")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(ai_table)

    elements.append(Paragraph("3. Explainable AI Visualization (Grad-CAM)", section_style))
    img_cells = []
    img_labels = []
    for label, p_str in [
        ("Original Scan", analysis.gradcam_original_path),
        ("Grad-CAM Heatmap", analysis.gradcam_heatmap_path),
        ("Overlay Explanation", analysis.gradcam_overlay_path),
    ]:
        p = Path(p_str)
        if p.is_file():
            img_cells.append(RLImage(str(p), width=52 * mm, height=52 * mm))
            img_labels.append(label)

    if img_cells:
        img_table = Table([img_cells, img_labels], colWidths=[58 * mm] * len(img_cells))
        img_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTSIZE", (0, 1), (-1, 1), 8),
                    ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#475569")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(img_table)

    elements.append(Paragraph("4. Clinician Review & Confirmed Assessment", section_style))
    elements.append(
        Paragraph(
            f"<b>Doctor Review Status:</b> {record.doctor_review_status} &nbsp;|&nbsp; "
            f"<b>Clinician Assessment:</b> {record.doctor_diagnosis}",
            body_style,
        )
    )
    elements.append(Spacer(1, 4))
    elements.append(
        Paragraph(
            f"<b>Clinical Notes:</b> {record.doctor_notes or 'No additional clinical notes provided.'}",
            body_style,
        )
    )

    elements.append(Paragraph("5. Blockchain Integrity & Audit Proof", section_style))
    bc_rows = [
        ["Canonical Record SHA-256", record.record_hash],
        ["Verification Status", record.blockchain_verification_status],
        ["Blockchain Tx Hash", record.blockchain_tx_hash or "Not yet anchored on-chain"],
        ["Created Timestamp", record.created_at.isoformat()],
    ]
    bc_table = Table(bc_rows, colWidths=[45 * mm, 133 * mm])
    bc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(bc_table)

    doc.build(elements)
    return pdf_path
