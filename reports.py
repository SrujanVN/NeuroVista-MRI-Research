from io import BytesIO
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

STUDENTS = [
    "Thimmaraju G (4mu23is049)",
    "Sheeba Fathima (4mu23is043)",
    "Archana TS (4mu23is003)",
    "Harshith Kumar (4mu23is019)",
]


def make_comparison_report(report_id, models, original):
    buf = BytesIO()
    page = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    page.setTitle("MRI model comparison report")
    page.setFillColor(colors.HexColor("#102B40"))
    page.rect(0, height - 85, width, 85, fill=1, stroke=0)
    page.setFillColor(colors.white)
    page.setFont("Helvetica-Bold", 20)
    page.drawString(32, height - 36, "MRI model comparison")
    page.setFont("Helvetica", 10)
    page.drawString(32, height - 57, "Research report | Not a clinical diagnosis")
    page.setFillColor(colors.HexColor("#17334A"))
    page.setFont("Helvetica", 9)
    page.drawString(32, height - 103, f"Report ID: {report_id}")
    page.drawString(32, height - 117, f"Created (UTC): {datetime.now(timezone.utc):%Y-%m-%d %H:%M}")
    from base64 import b64decode
    titles = {"densenet121": "DenseNet-121", "efficientnet_b3": "EfficientNet-B3"}
    for i, (name, result) in enumerate(models.items()):
        top = height - 145 - i * 242
        page.setFillColor(colors.HexColor("#087F83"))
        page.setFont("Helvetica-Bold", 14)
        page.drawString(32, top, titles.get(name, name))
        page.setFillColor(colors.HexColor("#17334A"))
        page.setFont("Helvetica-Bold", 11)
        page.drawString(32, top - 20, f"Predicted class: {result['class']}")
        for x, image, caption in [
            (32, original, "Input"),
            (190, ImageReader(BytesIO(b64decode(result["overlay_png"]))), "Grad-CAM"),
        ]:
            page.drawImage(ImageReader(image) if x == 32 else image, x, top - 183, 142, 142)
            page.setFont("Helvetica", 9)
            page.drawString(x, top - 195, caption)
        y = top - 49
        page.setFont("Helvetica-Bold", 10)
        page.drawString(356, y, "Class scores")
        for label, score in result["scores"].items():
            y -= 25
            page.setFont("Helvetica", 10)
            page.drawString(356, y, f"{label}: {score:.1%}")
    y = height - 637
    page.setFont("Helvetica", 9)
    page.drawString(32, y, "Scores are uncalibrated. Grad-CAM reflects model sensitivity.")
    page.drawString(32, y - 13, "Unknown is a trained class. Clinical assessment is required.")
    page.setFont("Helvetica-Bold", 11)
    page.drawString(32, y - 36, "Student project team")
    page.setFont("Helvetica", 10)
    for i, student in enumerate(STUDENTS):
        page.drawString(32 + (i % 2) * 260, y - 54 - (i // 2) * 16, student)
    page.showPage()
    page.save()
    return buf.getvalue()


def make_report(report_id, model_name, label, probabilities, original, overlay):
    buf = BytesIO()
    page = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    page.setTitle("MRI classification research report")
    page.setFillColor(colors.HexColor("#17334A"))
    page.rect(0, height - 94, width, 94, fill=1, stroke=0)
    page.setFillColor(colors.white)
    page.setFont("Helvetica-Bold", 20)
    page.drawString(36, height - 42, "MRI classification report")
    page.setFont("Helvetica", 10)
    page.drawString(36, height - 64, "Research prototype | Not a clinical diagnosis")
    page.setFillColor(colors.HexColor("#17334A"))
    y = height - 120
    for line in [
        f"Report ID: {report_id}",
        f"Created (UTC): {datetime.now(timezone.utc):%Y-%m-%d %H:%M}",
        f"Model: {model_name}",
        f"Predicted class: {label}",
    ]:
        page.setFont("Helvetica-Bold" if line.startswith("Predicted") else "Helvetica", 11)
        page.drawString(36, y, line)
        y -= 17
    y -= 5
    page.setFont("Helvetica-Bold", 11)
    page.drawString(36, y, "Model scores (softmax)")
    y -= 17
    page.setFont("Helvetica", 10)
    for name, score in probabilities.items():
        page.drawString(36, y, f"{name}: {score:.1%}")
        y -= 15
    y -= 12
    size = 195
    for x, image, caption in [(36, original, "Input (grayscale)"), (285, overlay, "Grad-CAM overlay")]:
        page.drawImage(ImageReader(image), x, y - size, size, size)
        page.setFont("Helvetica", 10)
        page.drawString(x, y - size - 15, caption)
    y -= size + 42
    page.setFont("Helvetica", 9)
    page.drawString(36, y, "Scores are uncalibrated. Grad-CAM highlights model sensitivity and is not proof of disease.")
    page.drawString(36, y - 13, "Unknown is a trained class, not a guarantee of detecting unfamiliar or poor-quality scans.")
    page.drawString(36, y - 26, "A qualified clinician must interpret MRI findings and patient history.")
    y -= 53
    page.setFont("Helvetica-Bold", 11)
    page.drawString(36, y, "Student project team")
    page.setFont("Helvetica", 10)
    for student in STUDENTS:
        y -= 15
        page.drawString(36, y, student)
    page.showPage()
    page.save()
    return buf.getvalue()
