# ui/steps/step6_hus.py
# Renders Step 6: Hardware Utilization Score.
# Calls:  HUSService.compute()

import streamlit as st
from services import HUSService, HUSResult, HardwareProfile, ChartService
from ui.components import section_header, animated_hus_gauge


def render(hw: HardwareProfile, gain_pct: float) -> HUSResult:
    section_header("🎯 Step 6 — Hardware Utilization Score")

    hus = HUSService.compute(hw, gain_pct)

    st.markdown(f"""
    <div style="background:#111827;border:1px solid #374151;
                border-radius:12px;padding:1.5rem;">
      <p style="color:#9ca3af;font-size:0.82rem;margin:0 0 1rem 0;line-height:1.6;">
        <b style="color:#d1d5db;">HUS Definition:</b>
        Composite score of how well the deployment config exploits available hardware —
        SIMD-matched threading, parallel session strategy, memory allocation,
        and thermal-aware spinning policy.
        <b style="color:#d1d5db;">Baseline 35%</b> = developer default (no tuning).
        Capped at 95%.
      </p>""", unsafe_allow_html=True)

    animated_hus_gauge(hus.before, hus.after)

    st.markdown(f"""
      <div style="margin-top:1rem;padding:1rem 1.2rem;background:#0a1a0a;
                  border-radius:8px;border:1px solid #14532d;
                  display:flex;align-items:center;gap:1rem;">
        <div style="font-size:2rem;font-weight:800;color:#4ade80;">+{hus.unlocked}%</div>
        <div>
          <div style="color:#d1d5db;font-weight:600;">hardware capability unlocked</div>
          <div style="color:#6b7280;font-size:0.82rem;">
            on the device you already own · zero configuration expertise required
          </div>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

    # HUS breakdown chart
    with st.expander("📊 HUS score breakdown by component"):
        img = ChartService.hus_breakdown_bars(hus.breakdown)
        st.image(img, use_container_width=True)
        st.caption("Each bar = contribution of that optimization to the total HUS score.")

    return hus
