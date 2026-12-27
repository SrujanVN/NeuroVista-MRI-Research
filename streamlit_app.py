import json
from base64 import b64encode
from pathlib import Path
from uuid import UUID

import streamlit as st

from app import compare, REPORTS
ROOT = Path(__file__).resolve().parent

st.set_page_config(page_title="NeuroVista | MRI Research", page_icon="🧠", layout="wide")

st.html("""
<style>
.stApp {background:#f1f5f7;color:#142d41}
.block-container {max-width:1200px;padding-top:2rem}
.nv-hero {background:linear-gradient(120deg,#102b40,#175466);border-radius:22px;padding:clamp(28px,5vw,64px);color:white;position:relative;overflow:hidden;display:flex;align-items:center;gap:20px}
.nv-copy {flex:1;position:relative;z-index:1}
.nv-hero h1 {font-size:clamp(36px,5vw,64px);line-height:1.08;letter-spacing:-2px;color:white;margin:18px 0}
.nv-hero h1 span {color:#79e6d0}
.nv-hero p {color:#c7dce4;font-size:18px;max-width:600px}
.nv-eyebrow {color:#75e3cd;font-size:12px;letter-spacing:2px;font-weight:700}
.nv-art {width:32%;min-width:130px;opacity:.85}
.nv-grid {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:12px 0}
.nv-card {background:white;border:1px solid #d8e4e9;border-radius:15px;padding:17px;box-shadow:0 3px 12px #17334a0b}
.nv-card b {color:#143449;display:block;font-size:17px}
.nv-card small {color:#526b7a}
.nv-avatar {display:grid;place-items:center;background:#dff1ed;color:#087e80;border-radius:50%;width:38px;height:38px;font-weight:700;margin-bottom:10px}
.nv-caption {color:#087e80;font-size:11px;letter-spacing:1.7px;font-weight:700}
.nv-brand {font-weight:750;font-size:25px;color:#143449;letter-spacing:-1px}
.nv-header-brand {display:flex;align-items:center;gap:10px;padding:2px 0 14px}
.nv-header-brand .nv-logo {display:grid;place-items:center;width:40px;height:40px;border-radius:12px;background:#102b40;color:#75e3cd;font-size:24px;font-weight:800}
.nv-header-brand strong {display:block;color:#142d41;font-size:22px;line-height:1.05;letter-spacing:-.8px}
.nv-header-brand small {display:block;color:#087e80;font-size:9px;letter-spacing:2px;font-weight:750;margin-top:4px}
.nv-site-header {display:flex;align-items:center;justify-content:space-between;gap:24px;width:100%;min-height:66px;padding:6px 4px 20px}
.nv-site-brand {display:flex;align-items:center;gap:10px;color:#142d41;text-decoration:none}
.nv-site-brand:hover {text-decoration:none}
.nv-site-logo {display:grid;place-items:center;width:42px;height:42px;border-radius:12px;background:#102b40;color:#75e3cd;font-size:24px;font-weight:800}
.nv-site-title {display:block;font-size:22px;font-weight:750;line-height:1.05;letter-spacing:-.8px}
.nv-site-subtitle {display:block;color:#087e80;font-size:9px;letter-spacing:2px;font-weight:750;margin-top:4px}
.nv-site-links {display:flex;align-items:center;gap:26px}
.nv-site-links a {color:#526b7a;font-size:15px;font-weight:650;text-decoration:none}
.nv-site-links a:hover {color:#087e80;text-decoration:underline;text-underline-offset:5px}
.nv-hero {min-height:350px}
.nv-art {width:38%;min-width:190px;max-height:360px;object-fit:contain;opacity:1;filter:drop-shadow(0 12px 24px #59e4d133)}
/* Keep controls legible across Streamlit light/dark browser preferences. */
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] label p,
[data-testid="stWidgetLabel"] p {color:#142d41 !important}
[data-testid="stFileUploaderDropzone"] {background:#fff !important;border:2px dashed #78aab1 !important}
[data-testid="stFileUploaderDropzone"] button {background:#e2f3f0 !important;color:#075d60 !important;border:1px solid #75aeb0 !important;font-weight:700 !important}
[data-testid="stFileUploaderDropzone"] button:hover {background:#cdebe6 !important;color:#064c50 !important}
[data-testid="stBaseButton-primary"] {background:#087e80 !important;color:#fff !important;border:1px solid #087e80 !important;font-weight:750 !important;opacity:1 !important;min-height:44px}
[data-testid="stBaseButton-primary"]:hover {background:#05696b !important;color:#fff !important;border-color:#05696b !important}
[data-testid="stBaseButton-primary"]:disabled {background:#557d80 !important;color:#fff !important;border-color:#557d80 !important;opacity:1 !important;cursor:not-allowed}
[data-testid="stAlert"] {background:#e5f2f1 !important;border:1px solid #b8d9d6 !important;color:#174b50 !important}
[data-testid="stAlert"] p {color:#174b50 !important}
.stProgress > div > div > div > div {background:#087e80 !important}
@media(max-width:700px){.nv-grid{grid-template-columns:repeat(2,1fr)}.nv-art{width:28%;min-width:100px;max-height:200px}}
</style>
""")

TEAM = [
    ("TG", "Thimmaraju G", "4mu23is049"),
    ("SF", "Sheeba Fathima", "4mu23is043"),
    ("AT", "Archana TS", "4mu23is003"),
    ("HK", "Harshith Kumar", "4mu23is019"),
]


def header():
    st.html("""
    <header class="nv-site-header">
      <a class="nv-site-brand" href="/" aria-label="NeuroVista home">
        <span class="nv-site-logo">N</span>
        <span><span class="nv-site-title">NeuroVista</span><span class="nv-site-subtitle">MRI RESEARCH</span></span>
      </a>
      <nav class="nv-site-links" aria-label="Main navigation">
        <a href="/">Overview</a><a href="/analysis">Analysis</a><a href="/#team">Project team</a>
      </nav>
    </header>
    """)


def home():
    header()
    brain = b64encode((ROOT / "assets" / "brain_scan.svg").read_bytes()).decode("ascii")
    st.html(f"""
    <section class="nv-hero"><div class="nv-copy">
    <div class="nv-eyebrow">NEUROIMAGING RESEARCH</div>
    <h1>Explore MRI patterns with <span>explainable AI.</span></h1>
    <p>Compare two trained neural networks for Parkinson’s MRI classification, with visual explanations and downloadable research reports.</p>
    </div>
    <img class="nv-art" src="data:image/svg+xml;base64,{brain}" alt="Illustrated brain scan with layered MRI contours"></section>
    """)
    st.page_link(analysis_page, label="Launch analysis →", icon="🔬")
    st.markdown("## Workspace capabilities")
    cols = st.columns(3)
    for col, title, description in zip(cols, ["Dual-model analysis", "Visual explanations", "Research reports"],
            ["Compare DenseNet-121 and EfficientNet-B3 on the same image.",
             "Review predicted-class Grad-CAM overlays for each network.",
             "Download a PDF containing both sets of results."]):
        with col:
            with st.container(border=True):
                st.markdown(f"### {title}")
                st.write(description)
    st.html('<div id="team"></div>')
    st.markdown("## Student research team")
    st.caption("Project contributors · University registration numbers")
    cards = "".join(f'<div class="nv-card"><div class="nv-avatar">{initials}</div><b>{name}</b><small>USN · {usn}</small></div>'
                    for initials, name, usn in TEAM)
    st.html('<div class="nv-grid">' + cards + '</div>')
    st.caption("Research prototype · Not intended for clinical diagnosis")


def analysis():
    header()
    st.caption("WORKSPACE / ANALYSIS")
    st.title("New MRI analysis")
    st.write("Upload a de-identified 2D MRI image to compare both trained models.")
    with st.container(border=True):
        st.subheader("Source image")
        image = st.file_uploader("Select an MRI image", type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"],
                                 help="Maximum 12 MB. Use a de-identified image.")
        if image:
            st.image(image.getvalue(), caption="Selected image", width=260)
        st.info("Both models produce class scores and a predicted-class Grad-CAM overlay.")
        if st.button("Run comparison →", type="primary"):
            if image is None:
                st.error("Select an MRI image before starting the comparison.")
                return
            if image.size > 12 * 1024 * 1024:
                st.error("Image exceeds 12 MB.")
                return
            try:
                with st.spinner("Running both models and creating the report…"):
                    result = compare(image.getvalue())
                st.session_state["report_id"] = result["report_id"]
                st.switch_page(results_page)
            except (ValueError, FileNotFoundError) as exc:
                st.error(str(exc))
    st.caption("Research use only. Use de-identified images. Generated reports remain on disk.")


def results():
    header()
    st.caption("WORKSPACE / RESULTS")
    st.title("Model comparison")
    report_id = st.session_state.get("report_id")
    if not report_id:
        st.info("Run an analysis to view results here.")
        st.page_link(analysis_page, label="Start analysis →")
        return
    try:
        report_id = str(UUID(report_id))
        data = json.loads((REPORTS / f"{report_id}.json").read_text(encoding="utf-8"))
    except (ValueError, FileNotFoundError):
        st.error("Saved analysis could not be found.")
        return
    from base64 import b64decode
    st.caption("Saved report · " + report_id)
    columns = st.columns(2)
    for col, (name, result) in zip(columns, data["models"].items()):
        with col:
            with st.container(border=True):
                st.caption("MODEL PREDICTION")
                st.subheader({"densenet121": "DenseNet-121", "efficientnet_b3": "EfficientNet-B3"}[name])
                st.metric("Predicted class", result["class"])
                a, b = st.columns(2)
                a.image(b64decode(data["original_png"]), caption="Input image")
                b.image(b64decode(result["overlay_png"]), caption="Grad-CAM overlay")
                st.markdown("**Class scores**")
                for label, score in result["scores"].items():
                    st.progress(float(score), text=f"{label} · {score:.1%}")
    st.warning("Scores are uncalibrated. Grad-CAM reflects model sensitivity. Unknown is a trained class. Clinical assessment is required.")
    pdf_bytes = (REPORTS / f"{report_id}.pdf").read_bytes()
    st.download_button("Download comparison PDF", pdf_bytes,
                       file_name=f"neurovista-{report_id}.pdf", mime="application/pdf", type="primary")
    with st.expander("Preview PDF"):
        import pymupdf
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as document:
            for index, page in enumerate(document):
                pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
                st.image(pixmap.tobytes("png"), caption=f"Report page {index + 1}",
                         use_container_width=True)
    st.page_link(analysis_page, label="Start another analysis →")


home_page = st.Page(home, title="Overview", icon="🏠", default=True)
analysis_page = st.Page(analysis, title="Analysis", icon="🔬")
results_page = st.Page(results, title="Results", icon="📊")
st.navigation([home_page, analysis_page, results_page], position="hidden").run()
