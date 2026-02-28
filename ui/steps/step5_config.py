# ui/steps/step5_config.py
# Renders Step 5: the generated deployment config snippet.
# This is the core product output — the config IS the value.

import streamlit as st
from services import HardwareProfile, SessionConfig
from ui.components import section_header


def render(hw: HardwareProfile, cfg: SessionConfig) -> str:
    """Returns the config code string (used later in PDF report)."""
    section_header("⚙️ Step 5 — Generated Deployment Configuration")

    config_code = f"""import onnxruntime as ort

# ── AeroEdge config for: {hw.cpu_name} ──
# Auto-generated · zero MLOps expertise required

opts = ort.SessionOptions()
opts.intra_op_num_threads = {cfg.intra_op_threads}       # physical cores only — no HT overhead
opts.inter_op_num_threads = 1                             # sequential node execution
opts.execution_mode       = ort.ExecutionMode.ORT_SEQUENTIAL
opts.enable_mem_pattern   = True                          # reuse tensor memory layout
opts.enable_cpu_mem_arena = True                          # pooled allocator — no malloc per call
opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
opts.add_session_config_entry("session.inter_op.allow_spinning", "0")

# For multi-client serving: run {hw.cpu_physical_cores} instances of this session
# (1 per physical core) instead of 1 shared session with {hw.cpu_physical_cores} threads
session = ort.InferenceSession("model.onnx", sess_options=opts,
                                providers=["{cfg.execution_provider}"])"""

    st.code(config_code, language="python")

    st.markdown(f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-top:0.8rem;">
      <div style="background:#1a0a0a;border:1px solid #7f1d1d;
                  border-radius:10px;padding:1rem;font-size:0.83rem;">
        <b style="color:#f87171;">Without AeroEdge:</b><br>
        <code style="color:#fca5a5;font-size:0.8rem;">
          ort.InferenceSession("model.onnx")
        </code><br>
        <span style="color:#6b7280;">
          No thread tuning · No arena · Default spin behaviour
        </span>
      </div>
      <div style="background:#0a1a0a;border:1px solid #14532d;
                  border-radius:10px;padding:1rem;font-size:0.83rem;">
        <b style="color:#4ade80;">With AeroEdge:</b><br>
        <span style="color:#86efac;">
          8-line config tuned to your exact CPU
        </span><br>
        <span style="color:#6b7280;">
          An MLOps engineer charges ₹80K–₹2L to know this.
          AeroEdge generates it in 30 seconds.
        </span>
      </div>
    </div>""", unsafe_allow_html=True)

    return config_code
