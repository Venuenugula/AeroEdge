# ui/sidebar.py
# Responsibility: render the left sidebar.
# Branding + Hardware Profile + Strategy
# No business logic here.

import streamlit as st
from pathlib import Path

from services import (
    HardwareService,
    HardwareProfile,
    SessionConfig,
    OptimizerService,
    ReportService
)

from ui.components import thermal_badge


def render_sidebar(hw: HardwareProfile, cfg: SessionConfig):
    with st.sidebar:

        # ==========================================================
        # LOGO (Brand Identity)
        # ==========================================================
        logo_path = Path(__file__).resolve().parent.parent / "assets" / "aeroedge_logo.png"

        st.image(
            str(logo_path),
            use_container_width=True
        )

        st.markdown(
            """
            <div style="
                text-align:center;
                padding:0.4rem 0 0.8rem 0;
                border-bottom:1px solid #1f2937;
                margin-bottom:0.8rem;
            "></div>
            """,
            unsafe_allow_html=True
        )

        # ==========================================================
        # HARDWARE PROFILE
        # ==========================================================
        st.markdown("## 🖥️ Hardware Profile")

        def sr(flag, name):
            color = "#22c55e" if flag else "#6b7280"
            icon = "✅" if flag else "○"
            return f'<span style="color:{color};">{icon} {name}</span><br>'

        temp_live = HardwareService.get_current_temp()

        st.markdown(
            f"""
            <div style="
                background:#111827;
                border:1px solid #1f2937;
                border-radius:10px;
                padding:1rem;
                font-family:'JetBrains Mono',monospace;
                font-size:0.78rem;
                line-height:2.1;
            ">

              <b style="color:#e30613;">CPU</b><br>
              <span style="color:#d1d5db;font-size:0.74rem;">
                {hw.cpu_name}
              </span><br><br>

              <b style="color:#e30613;">Cores / Threads</b><br>
              <span style="color:#d1d5db;">
                {hw.cpu_physical_cores} physical /
                {hw.cpu_logical_threads} logical
              </span><br><br>

              <b style="color:#e30613;">RAM</b><br>
              <span style="color:#d1d5db;">
                {hw.ram_total_gb} GB /
                {hw.ram_avail_gb} GB free
              </span><br><br>

              <b style="color:#e30613;">SIMD</b><br>
              {sr(hw.has_avx512, 'AVX-512')}
              {sr(hw.has_avx2, 'AVX2')}
              {sr(hw.has_avx, 'AVX')}

              <br><b style="color:#e30613;">NPU</b><br>
              <span style="color:{'#f59e0b' if hw.has_npu_hint else '#6b7280'};">
                {'🚀 Ryzen AI (detected)' if hw.has_npu_hint else '— Not detected'}
              </span><br><br>

              <b style="color:#e30613;">Live Temp</b><br>
              {thermal_badge(temp_live)}

            </div>
            """,
            unsafe_allow_html=True
        )

        # ==========================================================
        # STRATEGY PANEL
        # ==========================================================
        st.markdown("## 🎯 Strategy")

        st.markdown(
            f"""
            <div style="
                background:#111827;
                border:1px solid #e30613;
                border-radius:10px;
                padding:1rem;
                margin-top:0.3rem;
            ">

              <div style="
                    font-weight:700;
                    color:#e30613;
                    margin-bottom:0.6rem;
                    font-size:0.9rem;
              ">
                {cfg.strategy_label}
              </div>

              {"".join(
                  f'<div style="font-size:0.78rem;color:#d1d5db;margin-bottom:3px;">{r}</div>'
                  for r in cfg.rationale
              )}

              <div style="
                    margin-top:0.8rem;
                    padding:0.5rem;
                    background:#0d1117;
                    border-radius:6px;
                    font-size:0.72rem;
                    color:#6b7280;
              ">
                {OptimizerService.quantization_status()}<br>
                {ReportService.status()}
              </div>

            </div>
            """,
            unsafe_allow_html=True
        )

        # ==========================================================
        # FOOTER
        # ==========================================================
        st.markdown("---")
        st.caption("AeroEdge v3 · AMD Slingshot")
