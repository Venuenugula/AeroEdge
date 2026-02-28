# ui/steps/step1_fingerprint.py
# Renders the hardware fingerprint panel.
# Reads from: HardwareProfile, SessionConfig
# Writes to:  nothing (display only)

import streamlit as st
from services import HardwareProfile, SessionConfig
from ui.components import section_header


def render(hw: HardwareProfile, cfg: SessionConfig):
    section_header("🔬 Step 1 — Hardware Fingerprint")

    avx_label = ("AVX-512 (512-bit)" if hw.has_avx512
                 else "AVX2 (256-bit)" if hw.has_avx2 else "AVX (128-bit)")
    avx_color = "#4ade80" if hw.has_avx512 else "#f59e0b"
    avx_note  = ("Near theoretical peak for batch=1 FP32"
                 if hw.has_avx512 else "Good FP32 throughput via 256-bit vectors")

    st.markdown(f"""
    <div style="background:#111827;border:1px solid #1f2937;border-radius:12px;
                padding:1.5rem;display:grid;
                grid-template-columns:1fr 1fr 1fr;gap:1.2rem;">
      <div>
        <div style="font-size:0.68rem;color:#6b7280;text-transform:uppercase;
                    letter-spacing:0.1em;margin-bottom:6px;">Processor</div>
        <div style="color:#f9fafb;font-size:0.88rem;font-weight:600;">{hw.cpu_name}</div>
        <div style="color:#6b7280;font-size:0.76rem;margin-top:4px;">
          {hw.cpu_physical_cores} cores / {hw.cpu_logical_threads} threads
        </div>
      </div>
      <div>
        <div style="font-size:0.68rem;color:#6b7280;text-transform:uppercase;
                    letter-spacing:0.1em;margin-bottom:6px;">SIMD Capability</div>
        <div style="color:{avx_color};font-size:0.88rem;font-weight:600;">{avx_label}</div>
        <div style="color:#6b7280;font-size:0.76rem;margin-top:4px;">{avx_note}</div>
      </div>
      <div>
        <div style="font-size:0.68rem;color:#6b7280;text-transform:uppercase;
                    letter-spacing:0.1em;margin-bottom:6px;">Optimal Config</div>
        <div style="color:#f9fafb;font-size:0.88rem;font-weight:600;">
          {cfg.intra_op_threads} threads · {hw.cpu_physical_cores}-session parallel
        </div>
        <div style="color:#6b7280;font-size:0.76rem;margin-top:4px;">
          1 session per core · arena + no-spin
        </div>
      </div>
    </div>
    <div style="background:#0d1117;border-left:3px solid #e30613;
                padding:0.8rem 1rem;margin-top:0.8rem;
                border-radius:0 8px 8px 0;font-size:0.83rem;color:#9ca3af;">
      <b style="color:#e30613;">AeroEdge verdict:</b>&nbsp;
      {"AVX-512 detected — FP32 GEMM already near peak at batch=1. "
       "Optimization target: <b>sustained multi-stream throughput</b>, not single-inference latency."
       if hw.has_avx512 else
       "Session-level config + INT8 quantization will both yield measurable gains."}
    </div>""", unsafe_allow_html=True)
