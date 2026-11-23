"""PlantDoc AI — PDF Report Generator

Generates professional, scientifically honest diagnostic reports using ReportLab.
Follows Vision Engine 2.0 standards:
- Decoupled Plant Identification & Disease Classification
- Calibrated model confidence reporting
- Uncertainty & OOD distribution analysis
- Explicit labeling of project-defined severity and visual region estimates
- Complete model versioning and diagnostic scope transparency
"""

import io
import json
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, HRFlowable, KeepTogether,
)

# Color palette matching visual identity
BOTANICAL = colors.HexColor("#4A6741")
GRAPHITE = colors.HexColor("#2C3E50")
WARM_BG = colors.HexColor("#FAF9F6")
BORDER = colors.HexColor("#E5E2DC")
RUST = colors.HexColor("#A0522D")
AMBER = colors.HexColor("#B8860B")
MUTED = colors.HexColor("#6B7280")


def generate_diagnosis_report(diagnosis_data: dict, image_paths: dict) -> bytes:
    """
    Generate a PDF diagnosis report conforming to Vision Engine 2.0 scientific standards.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=22,
        spaceAfter=3 * mm,
        textColor=BOTANICAL,
        fontName="Helvetica-Bold",
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        spaceAfter=5 * mm,
        textColor=MUTED,
        fontName="Helvetica",
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=11,
        spaceBefore=6 * mm,
        spaceAfter=3 * mm,
        textColor=BOTANICAL,
        fontName="Helvetica-Bold",
    )
    body_style = ParagraphStyle(
        "BodyText",
        parent=styles["Normal"],
        fontSize=9,
        spaceAfter=2.5 * mm,
        textColor=GRAPHITE,
        fontName="Helvetica",
        leading=13,
    )
    table_label_style = ParagraphStyle(
        "TableLabel",
        parent=styles["Normal"],
        fontSize=8,
        textColor=MUTED,
        fontName="Helvetica-Bold",
    )
    table_val_style = ParagraphStyle(
        "TableValue",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=GRAPHITE,
        fontName="Helvetica",
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontSize=7.5,
        textColor=MUTED,
        fontName="Helvetica-Oblique",
        leading=10.5,
    )

    elements = []

    # ========================================================
    # HEADER
    # ========================================================
    elements.append(Paragraph("PLANTDOC AI — VISION ENGINE 2.0", title_style))
    diag_num = diagnosis_data.get("diagnosis_number", "—")
    diag_str = f"PD-{diag_num:06d}" if isinstance(diag_num, int) else f"{diag_num}"
    created = diagnosis_data.get("created_at")
    if isinstance(created, datetime):
        created_str = created.strftime("%Y-%m-%d  %H:%M:%S UTC")
    elif isinstance(created, str):
        created_str = created[:19].replace("T", "  ") + " UTC"
    else:
        created_str = datetime.now().strftime("%Y-%m-%d  %H:%M:%S UTC")
    elements.append(Paragraph(
        f"Assistive Computer Vision Diagnostic Report &nbsp;&bull;&nbsp; Specimen: <b>{diag_str}</b> &nbsp;&bull;&nbsp; Date: {created_str}",
        subtitle_style,
    ))
    elements.append(HRFlowable(width="100%", thickness=0.75, color=BOTANICAL))
    elements.append(Spacer(1, 3 * mm))

    # Parse alternatives for gap & uncertainty
    alt_data = {}
    if diagnosis_data.get("disease_alternatives"):
        try:
            raw_alt = diagnosis_data.get("disease_alternatives")
            if isinstance(raw_alt, str):
                alt_data = json.loads(raw_alt)
            elif isinstance(raw_alt, dict):
                alt_data = raw_alt
        except Exception:
            alt_data = {}

    second_pred = alt_data.get("second_prediction") or diagnosis_data.get("second_prediction", "—")
    second_conf = alt_data.get("second_confidence") or diagnosis_data.get("second_confidence")
    conf_gap = alt_data.get("confidence_gap") or diagnosis_data.get("confidence_gap")
    is_ood = alt_data.get("is_ood", False)
    status_str = diagnosis_data.get("status", "completed").upper()

    # ========================================================
    # SECTION 1: PLANT IDENTIFICATION
    # ========================================================
    elements.append(Paragraph("1. BOTANICAL SPECIMEN IDENTIFICATION", heading_style))
    plant_name = diagnosis_data.get("plant_common_name") or diagnosis_data.get("crop_name") or "Unidentified Plant"
    plant_sci = diagnosis_data.get("plant_scientific_name", "—")
    plant_conf = diagnosis_data.get("plant_id_confidence")
    plant_conf_str = f"{plant_conf * 100:.1f}%" if plant_conf is not None else "Heuristic / Contextual"
    plant_status = "Identified" if diagnosis_data.get("disease_supported", True) else "Species Outside Diagnostic Scope"

    plant_table_data = [
        [Paragraph("PLANT SPECIES", table_label_style), Paragraph(f"<b>{plant_name}</b>", table_val_style)],
        [Paragraph("SCIENTIFIC NAME", table_label_style), Paragraph(f"<i>{plant_sci}</i>", table_val_style)],
        [Paragraph("IDENTIFICATION CONFIDENCE", table_label_style), Paragraph(plant_conf_str, table_val_style)],
        [Paragraph("TAXONOMIC STATUS", table_label_style), Paragraph(plant_status, table_val_style)],
    ]
    t_plant = Table(plant_table_data, colWidths=[5 * cm, 12 * cm])
    t_plant.setStyle(TableStyle([
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(t_plant)
    elements.append(Spacer(1, 4 * mm))

    # ========================================================
    # SECTION 2: DISEASE CLASSIFICATION & CALIBRATION
    # ========================================================
    elements.append(Paragraph("2. DISEASE CLASSIFICATION & VISUAL MATCH ANALYSIS", heading_style))
    disease_name = diagnosis_data.get("disease_name", "—")
    dis_conf = diagnosis_data.get("disease_confidence")
    dis_conf_str = f"{dis_conf * 100:.1f}%" if dis_conf is not None else "Unavailable"
    
    sec_conf_str = f"{second_conf * 100:.1f}%" if second_conf is not None else "—"
    gap_str = f"{conf_gap * 100:.1f} percentage points" if conf_gap is not None else "—"
    ood_str = "Visual Characteristics Require Verification" if is_ood else "Within Core Visual Scope"

    disease_table_data = [
        [Paragraph("TOP VISUAL ANALYSIS RESULT", table_label_style), Paragraph(f"<b>{disease_name}</b>", table_val_style)],
        [Paragraph("ANALYSIS CONFIDENCE", table_label_style), Paragraph(dis_conf_str, table_val_style)],
        [Paragraph("ALTERNATIVE VISUAL MATCH", table_label_style), Paragraph(f"{second_pred} ({sec_conf_str})", table_val_style)],
        [Paragraph("SEPARATION MARGIN", table_label_style), Paragraph(gap_str, table_val_style)],
        [Paragraph("SPECIMEN STATUS", table_label_style), Paragraph(ood_str, table_val_style)],
        [Paragraph("OVERALL DIAGNOSTIC STATE", table_label_style), Paragraph(f"<b>{status_str}</b>", table_val_style)],
    ]
    t_disease = Table(disease_table_data, colWidths=[5 * cm, 12 * cm])
    t_disease.setStyle(TableStyle([
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(t_disease)
    elements.append(Spacer(1, 4 * mm))

    # ========================================================
    # SECTION 3: VISUAL REGION & SEVERITY (PROJECT ESTIMATES)
    # ========================================================
    elements.append(Paragraph("3. VISUAL LESION REGION & PROJECT ESTIMATED SEVERITY", heading_style))
    sev_cat = diagnosis_data.get("severity_category", "—").replace("_", " ").title()
    affected_pct = diagnosis_data.get("affected_area_percentage")
    affected_str = f"{affected_pct:.1f}%" if affected_pct is not None else "—"

    sev_table_data = [
        [Paragraph("ESTIMATED VISUAL REGION", table_label_style), Paragraph(f"{affected_str} (Project color-segmentation estimate)", table_val_style)],
        [Paragraph("SEVERITY CATEGORY", table_label_style), Paragraph(f"{sev_cat} (Project heuristic threshold)", table_val_style)],
    ]
    t_sev = Table(sev_table_data, colWidths=[5 * cm, 12 * cm])
    t_sev.setStyle(TableStyle([
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(t_sev)
    elements.append(Spacer(1, 1.5 * mm))
    elements.append(Paragraph(
        "<b>Notice:</b> Severity categories and affected visual area percentages are calculated via automated color space filtering. "
        "They represent project-defined visual estimates and are NOT laboratory-confirmed biological disease severity measurements.",
        disclaimer_style,
    ))
    elements.append(Spacer(1, 4 * mm))

    # ========================================================
    # SECTION 4: COMPUTER-VISION METHODOLOGY & SCOPE
    # ========================================================
    elements.append(Paragraph("4. COMPUTER-VISION METHODOLOGY & DIAGNOSTIC SCOPE", heading_style))
    model_name = diagnosis_data.get("model_provider", "PlantDoc MobileNetV2 Vision Engine")
    model_ver = diagnosis_data.get("model_version", "2.1.0")
    is_mobilenet = any(k in model_name.lower() for k in ["mobilenet", "neural", "deep learning", "production"])

    methodology = (
        "MobileNetV2 Deep Residual Convolutional Neural Network with Temperature Scaling (T=1.35) and authentic Grad-CAM backpropagation on backbone.features[18]"
        if is_mobilenet
        else "OpenCV HSV Color-Space Anomaly Detection, Canny Edge Gradients & Lesion Morphology"
    )
    resolution = "224x224 RGB Normalized (ImageNet Mean/Std)" if is_mobilenet else "Preserves native resolution up to 512px with aspect-ratio preservation"
    scope = (
        "38 disease classes across 14 agricultural crops (PlantVillage Dataset, 87,000 real agricultural images)"
        if is_mobilenet
        else "Heuristic foliar disease symptom detection and healthy condition verification"
    )

    model_table_data = [
        [Paragraph("ENGINE NAME & VERSION", table_label_style), Paragraph(f"<b>{model_name}</b> &nbsp;&bull;&nbsp; Version {model_ver}", table_val_style)],
        [Paragraph("ANALYSIS METHODOLOGY", table_label_style), Paragraph(methodology, table_val_style)],
        [Paragraph("INPUT RESOLUTION", table_label_style), Paragraph(resolution, table_val_style)],
        [Paragraph("SUPPORTED CROPS", table_label_style), Paragraph("Tomato, Potato, Rice, Maize, Wheat, Apple, Grape, Peach, Bell Pepper, Cherry, Strawberry", table_val_style)],
        [Paragraph("DIAGNOSTIC SCOPE", table_label_style), Paragraph(scope, table_val_style)],
    ]
    t_model = Table(model_table_data, colWidths=[5 * cm, 12 * cm])
    t_model.setStyle(TableStyle([
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(t_model)
    elements.append(Spacer(1, 4 * mm))

    # ========================================================
    # SECTION 5: VISUAL EVIDENCE (Images, Segmentation, Evidence Map)
    # ========================================================
    elements.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
    elements.append(Paragraph("5. COMPUTER-VISION EVIDENCE & LESION LOCALIZATION", heading_style))
    elements.append(Paragraph(
        "Visual evidence displays the original specimen alongside dual-color segmentation and computer-vision evidence map.",
        body_style,
    ))

    for img_type, img_label, img_desc in [
        ("original", "Original Leaf Specimen", "The unprocessed image as uploaded for diagnostic evaluation."),
        ("segmentation", "Dual-Color Segmentation Analysis", "Green indicates identified leaf tissue; highlighted mask indicates estimated visual lesion region."),
        ("gradcam", "Computer-Vision Evidence Map", "Highlights color variation, edge gradients, and lesion patterns identified during image analysis."),
    ]:
        if img_type in image_paths and image_paths[img_type]:
            try:
                elements.append(Paragraph(f"<b>{img_label}</b> &mdash; <font color='#6B7280'>{img_desc}</font>", body_style))
                elements.append(Spacer(1, 1.5 * mm))
                img = RLImage(image_paths[img_type], width=13 * cm, height=8.5 * cm)
                img.hAlign = "LEFT"
                elements.append(img)
                elements.append(Spacer(1, 4 * mm))
            except Exception:
                elements.append(Paragraph(f"[{img_label} unavailable]", disclaimer_style))

    # ========================================================
    # SECTION 6: KNOWLEDGE BASE & SCIENTIFIC CITATIONS
    # ========================================================
    disease_info = diagnosis_data.get("disease_info")
    if disease_info:
        elements.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
        elements.append(Paragraph("6. BOTANICAL CONDITION REFERENCE", heading_style))

        if disease_info.get("symptoms"):
            elements.append(Paragraph("<b>Reported Botanical Symptoms:</b>", body_style))
            elements.append(Paragraph(disease_info["symptoms"], body_style))

        if disease_info.get("causes"):
            elements.append(Paragraph("<b>Causal Pathogen & Etiology:</b>", body_style))
            elements.append(Paragraph(disease_info["causes"], body_style))

        if disease_info.get("prevention"):
            elements.append(Paragraph("<b>Preventative Management Practices:</b>", body_style))
            elements.append(Paragraph(disease_info["prevention"], body_style))

        if disease_info.get("treatment_info"):
            elements.append(Paragraph("<b>Extension Recommended Interventions:</b>", body_style))
            elements.append(Paragraph(disease_info["treatment_info"], body_style))

    # ========================================================
    # SECTION 7: DISCLAIMER & ACADEMIC LIMITATIONS
    # ========================================================
    elements.append(Spacer(1, 6 * mm))
    elements.append(HRFlowable(width="100%", thickness=0.75, color=BOTANICAL))
    elements.append(Spacer(1, 3 * mm))
    elements.append(Paragraph(
        "<b>SCIENTIFIC & REGULATORY DISCLAIMER:</b> This report is generated by PlantDoc AI, an assistive computer-vision "
        "and machine-learning research system. The predictions, calibrated confidence scores, and visual explanations "
        "are assistive in nature and do not constitute an authoritative agronomic or phytosanitary diagnosis. "
        "Confidence scores reflect model activation strength and temperature-calibrated posterior probabilities; they do not "
        "guarantee real-world ground truth. High confidence does not preclude rare pathogens or atypical physiological disorders. "
        "Severe weather, nutrient deficiencies, pesticide phytotoxicity, and non-supported species can trigger out-of-distribution "
        "abnormalities. Always consult a certified agricultural extension specialist or plant pathologist before applying chemical interventions.",
        disclaimer_style,
    ))
    elements.append(Spacer(1, 2 * mm))
    elements.append(Paragraph(
        f"PlantDoc AI Vision Engine v{model_ver} &nbsp;&bull;&nbsp; Generated {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}",
        disclaimer_style,
    ))

    doc.build(elements)
    return buffer.getvalue()
