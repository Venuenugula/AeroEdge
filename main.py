"""
main.py — AeroEdge v3 entry point.

This file is a PURE ORCHESTRATOR.
It contains zero business logic, zero benchmark code, zero HTML.
Its only job:
  1. Apply global Streamlit config + CSS
  2. Cache the hardware profile (run once per session)
  3. Handle file upload + cost sliders
  4. Call each step module in order
  5. Pass results between steps

To add a new pipeline step:
  - Create ui/steps/stepN_name.py
  - Add one line here calling render()
  - Done. No other file needs to change.

To change business logic:
  - Change the relevant service in services/
  - main.py never needs to change.
"""

import os
import tempfile
import streamlit as st

# ── Services (business logic) ─────────────────────────────────────────────────
from services import HardwareService

# ── UI steps (presentation) ───────────────────────────────────────────────────
from ui.sidebar  import render_sidebar
from ui.steps    import (step1_fingerprint, step2_baseline, step3_optimize,
                         step4_throughput,  step5_config,   step6_hus,
                         step7_cost,        step8_download)
from ui.components import divider
from config import (COST_TDP, COST_ELEC, COST_DEVICE,
                    COST_MO_PREDS, COST_CLOUD_1M, BRAND)


# ── Global CSS ────────────────────────────────────────────────────────────────

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;800&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] {
    background: #0a0a0f !important;
    color: #e5e7eb !important;
}
h1,h2,h3,h4 { font-family: 'Syne', sans-serif !important; }
code, pre    { font-family: 'JetBrains Mono', monospace !important; }

.stButton > button {
    background: #e30613 !important; color: #fff !important;
    border: none !important; border-radius: 8px !important;
    font-weight: 700 !important; padding: 0.65rem 1.5rem !important;
    width: 100% !important; font-size: 1rem !important;
}
.stButton > button:hover { background: #b50010 !important; }

.stDownloadButton > button {
    background: #1d4ed8 !important; color: #fff !important;
    border: none !important; border-radius: 8px !important;
    font-weight: 700 !important; padding: 0.65rem 1.5rem !important;
    width: 100% !important; font-size: 0.95rem !important;
}
div[data-testid="stFileUploader"] {
    background: #111827 !important;
    border: 2px dashed #374151 !important;
    border-radius: 12px !important;
}
.stAlert > div { border-radius: 10px !important; }
</style>
"""

HEADER_HTML = f"""
<div style="background:linear-gradient(135deg,#0d0d14 0%,#13131e 50%,#0d0d14 100%);
            border:1px solid {BRAND};border-radius:16px;
            padding:2rem 2.5rem;margin-bottom:1.5rem;
            box-shadow:0 0 40px rgba(227,6,19,0.08);">
  <div style="display:flex;align-items:center;gap:12px;margin-bottom:0.5rem;">
    <span style="font-size:2rem;">⚡</span>
    <h1 style="margin:0;color:#fff;font-size:2rem;letter-spacing:-0.02em;">AeroEdge</h1>
    <span style="background:{BRAND};color:#fff;font-size:0.65rem;font-weight:700;
                 padding:3px 8px;border-radius:4px;letter-spacing:0.1em;">v3</span>
  </div>
  <p style="margin:0;color:#9ca3af;font-size:0.92rem;">
    Adaptive AI Deployment Optimizer &nbsp;·&nbsp; AMD Slingshot Demo</p>
  <p style="margin:0.8rem 0 0;color:#d1d5db;font-size:0.98rem;
            max-width:700px;line-height:1.6;">
    Drop your model. AeroEdge fingerprints your hardware, generates the correct
    deployment config, benchmarks real production throughput, validates quantization
    accuracy, and produces a take-away PDF report — automatically.
  </p>
</div>
"""

FOOTER_HTML = """
<div style="margin-top:3rem;padding:1.5rem;text-align:center;
            border-top:1px solid #1f2937;color:#4b5563;font-size:0.82rem;line-height:1.8;">
  <span style="color:#e30613;font-weight:700;">⚡ AeroEdge v3</span>
  &nbsp;·&nbsp; AMD Slingshot Hackathon
  &nbsp;·&nbsp;
  <em style="color:#6b7280;">"You already own the hardware. You're just not using it."</em>
</div>
"""

EMPTY_STATE_HTML = """
<div style="background:#111827;border:1px solid #1f2937;border-radius:14px;
            padding:3.5rem;text-align:center;margin-top:1rem;">
  <div style="font-size:3.5rem;margin-bottom:1rem;">⚡</div>
  <div style="color:#6b7280;font-size:1rem;line-height:1.9;">
    Upload an ONNX model above to begin.<br>
    <span style="font-size:0.85rem;color:#4b5563;">
      Hardware profiled · Config generated · Throughput benchmarked ·
      Accuracy validated · PDF report ready to download
    </span>
  </div>
</div>
"""


# ── App ───────────────────────────────────────────────────────────────────────

def main():
    st.set_page_config(page_title="AeroEdge", page_icon="⚡", layout="wide")
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
    st.markdown(HEADER_HTML, unsafe_allow_html=True)

    # ── Hardware profile (cached for session) ─────────────────────────────────
    if "hw" not in st.session_state:
        with st.spinner("Scanning hardware..."):
            st.session_state.hw  = HardwareService.get_profile()
            st.session_state.cfg = HardwareService.recommend_config(st.session_state.hw)

    hw  = st.session_state.hw
    cfg = st.session_state.cfg

    # ── Sidebar ───────────────────────────────────────────────────────────────
    render_sidebar(hw, cfg)

    # ── Upload + cost sliders ─────────────────────────────────────────────────
    col_up, col_cost = st.columns([3, 2], gap="large")

    with col_up:
        st.markdown("### 📂 Upload ONNX Model")
        st.caption("ResNet-50 recommended · MobileNetV2 also works")
        uploaded = st.file_uploader("Drop .onnx file", type=["onnx"],
                                    label_visibility="collapsed")

    with col_cost:
        st.markdown("### 💰 Cost Assumptions")
        tdp       = st.slider("Device TDP (watts)",          5,   125,  COST_TDP)
        elec_rate = st.slider("Electricity (₹/kWh)",         4.0, 12.0, COST_ELEC, step=0.5)
        dev_cost  = st.number_input("Device cost (₹)",       value=COST_DEVICE,   step=5_000)
        mo_preds  = st.number_input("Monthly predictions",   value=COST_MO_PREDS, step=100_000)
        cloud_1m  = st.number_input("Cloud cost per 1M (₹)", value=COST_CLOUD_1M, step=500)

    # ── Empty state ───────────────────────────────────────────────────────────
    if uploaded is None:
        st.markdown(EMPTY_STATE_HTML, unsafe_allow_html=True)
        st.markdown(FOOTER_HTML,      unsafe_allow_html=True)
        return

    # ── Pipeline ──────────────────────────────────────────────────────────────
    with tempfile.TemporaryDirectory() as tmp:
        src_path = os.path.join(tmp, "model.onnx")
        dst_path = os.path.join(tmp, "model_optimized.onnx")

        with open(src_path, "wb") as f:
            f.write(uploaded.read())

        model_name = uploaded.name
        divider()

        # Record temperature before any benchmarking starts
        temp_before = HardwareService.get_current_temp()

        # Step 1 — Hardware fingerprint
        step1_fingerprint.render(hw, cfg)

        # Step 2 — Baseline latency benchmark
        base = step2_baseline.render(src_path, hw, cfg)

        # Step 3 — Optimization + accuracy validation
        opt_result, acc, opt_bench = step3_optimize.render(
            src_path, dst_path, cfg, base
        )

        # Step 4 — Production throughput benchmark
        tps_base, tps_opt, n_sessions, gain_pct = step4_throughput.render(
            src_path, hw, temp_before
        )

        # Step 5 — Generated deployment config
        config_code = step5_config.render(hw, cfg)

        # Step 6 — Hardware Utilization Score
        hus = step6_hus.render(hw, gain_pct)

        # Step 7 — Cost intelligence
        cr = step7_cost.render(
            mean_ms=base.mean_ms,
            tdp=float(tdp), elec=float(elec_rate),
            dev_cost=float(dev_cost), cloud_1m=float(cloud_1m),
            mo_preds=int(mo_preds),
        )

        # Step 8 — Downloads (model + PDF)
        step8_download.render(
            model_name=model_name,
            opt_result=opt_result,
            hw=hw, cfg=cfg,
            base=base, opt_bench=opt_bench,
            tps_base=tps_base, tps_opt=tps_opt,
            n_sessions=n_sessions,
            hus=hus, cr=cr, acc=acc,
            config_code=config_code,
        )

    st.markdown(FOOTER_HTML, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
