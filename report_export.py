from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime


# =========================
# KPI CALCULATION
# =========================
def calculate_kpi(row):

    ar = 0
    pr = 0
    qr = 0

    if row.get("planned_time"):
        ar = row.get("operating_time", 0) / row["planned_time"]

    if row.get("operating_time"):
        pr = row.get("total_units", 0) / (row["operating_time"] * 10)

    if row.get("total_units"):
        qr = row.get("good_units", 0) / row["total_units"]

    oee = ar * pr * qr

    return ar, pr, qr, oee


# =========================
# PDF EXPORT FUNCTION
# =========================
def export_machine_pdf(filename, machine_id, df):

    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()

    elements = []

    # =====================
    # TITLE
    # =====================
    elements.append(Paragraph(f"Machine Report: {machine_id}", styles["Title"]))
    elements.append(Spacer(1, 12))

    elements.append(
        Paragraph(
            f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}",
            styles["Normal"]
        )
    )
    elements.append(Spacer(1, 12))

    # =====================
    # TABLE HEADER
    # =====================
    table_data = [["Timestamp", "Good", "Defect", "Operating", "AR", "PR", "QR", "OEE"]]

    # store KPI values for highlighting
    kpi_rows = []

    # =====================
    # BUILD TABLE
    # =====================
    for _, row in df.iterrows():

        ar, pr, qr, oee = calculate_kpi(row)

        kpi_rows.append((ar, pr, qr, oee))

        table_data.append([
            str(row.get("timestamp", "")),
            row.get("good_units", 0),
            row.get("defective_units", 0),
            row.get("operating_time", 0),
            f"{ar:.2%}",
            f"{pr:.2%}",
            f"{qr:.2%}",
            f"{oee:.2%}",
        ])

    table = Table(table_data)

    # =====================
    # BASE STYLE
    # =====================
    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ])

    # =========================
    # HIGHLIGHT LOW KPI VALUES
    # =========================
    for i, (ar, pr, qr, oee) in enumerate(kpi_rows, start=1):

        # AR
        if ar < .60:
            style.add("TEXTCOLOR", (4, i), (4, i), colors.red)

        # PR
        if pr < .60:
            style.add("TEXTCOLOR", (5, i), (5, i), colors.red)

        # QR
        if qr < .60:
            style.add("TEXTCOLOR", (6, i), (6, i), colors.red)

        # OEE
        if oee < .60:
            style.add("TEXTCOLOR", (7, i), (7, i), colors.red)

    table.setStyle(style)

    elements.append(table)

    doc.build(elements)

    return filename