# ui/components.py
# Responsibility: reusable visual widgets.
# To restyle a widget globally, change it here once.
# All components are pure functions: data in → HTML/st calls out.

import streamlit as st
from config import BRAND


def metric_card(label: str, value: str, delta: str = "", positive: bool = True):
    col = "#4ade80" if positive else "#f87171"
    d   = (f'<div style="font-size:0.78rem;color:{col};margin-top:3px;">{delta}</div>'
           if delta else "")
    st.markdown(f"""
    <div style="background:#111827;border:1px solid #1f2937;border-radius:10px;
                padding:1rem;text-align:center;height:100%;">
      <div style="font-size:0.65rem;color:#6b7280;text-transform:uppercase;
                  letter-spacing:0.1em;margin-bottom:4px;">{label}</div>
      <div style="font-size:1.4rem;font-weight:700;color:#f9fafb;">{value}</div>
      {d}
    </div>""", unsafe_allow_html=True)


def animated_hus_gauge(before: float, after: float):
    """CSS-animated progress bars sweeping from baseline to after-score on page load."""
    st.markdown(f"""
    <style>
    @keyframes sweepGreen {{
      from {{ width: {before}%; }} to {{ width: {after}%; }}
    }}
    .hus-after {{ animation: sweepGreen 1.3s ease-out forwards; }}
    </style>
    <div style="margin:10px 0;">
      <div style="display:flex;justify-content:space-between;font-size:0.85rem;
                  color:#d1d5db;margin-bottom:5px;">
        <span>Before AeroEdge — default config</span>
        <span style="color:#f87171;font-weight:700;">{before}%</span>
      </div>
      <div style="background:#1f2937;border-radius:9999px;height:16px;overflow:hidden;">
        <div style="width:{before}%;background:#f87171;height:100%;border-radius:9999px;"></div>
      </div>
    </div>
    <div style="margin:10px 0;">
      <div style="display:flex;justify-content:space-between;font-size:0.85rem;
                  color:#d1d5db;margin-bottom:5px;">
        <span>After AeroEdge — hardware-matched config</span>
        <span style="color:#4ade80;font-weight:700;">{after}%</span>
      </div>
      <div style="background:#1f2937;border-radius:9999px;height:16px;overflow:hidden;">
        <div class="hus-after"
             style="width:{after}%;background:linear-gradient(90deg,{BRAND},#4ade80);
                    height:100%;border-radius:9999px;"></div>
      </div>
    </div>""", unsafe_allow_html=True)


def thermal_badge(temp_c, warn: bool = False) -> str:
    if temp_c is None:
        return '<span style="color:#6b7280;font-size:0.82rem;">Thermal: N/A</span>'
    color = "#f87171" if temp_c > 80 else "#f59e0b" if temp_c > 70 else "#4ade80"
    note  = " ⚠️ Near throttle!" if warn else ""
    return (f'<span style="background:#1f2937;padding:4px 10px;border-radius:6px;'
            f'color:{color};font-size:0.82rem;font-weight:600;">'
            f'🌡️ {temp_c}°C{note}</span>')


def section_header(title: str):
    st.markdown(f"### {title}")


def divider():
    st.markdown("---")


def before_after_cards(label_before: str, val_before: str, sub_before: str,
                       label_after:  str, val_after:  str, sub_after:  str,
                       speedup: float):
    sc = "#93c5fd" if speedup >= 1.0 else "#f87171"
    b_, a_, s_ = st.columns(3)
    with b_:
        st.markdown(f"""<div style="background:#1a0a0a;border:1px solid #7f1d1d;
            border-radius:10px;padding:1rem;text-align:center;">
            <div style="color:#f87171;font-size:0.68rem;text-transform:uppercase;
                        letter-spacing:0.1em;">{label_before}</div>
            <div style="color:#fca5a5;font-size:1.5rem;font-weight:700;">{val_before}</div>
            <div style="color:#6b7280;font-size:0.75rem;">{sub_before}</div>
            </div>""", unsafe_allow_html=True)
    with a_:
        st.markdown(f"""<div style="background:#0a1a0a;border:1px solid #14532d;
            border-radius:10px;padding:1rem;text-align:center;">
            <div style="color:#4ade80;font-size:0.68rem;text-transform:uppercase;
                        letter-spacing:0.1em;">{label_after}</div>
            <div style="color:#86efac;font-size:1.5rem;font-weight:700;">{val_after}</div>
            <div style="color:#6b7280;font-size:0.75rem;">{sub_after}</div>
            </div>""", unsafe_allow_html=True)
    with s_:
        st.markdown(f"""<div style="background:#0a0a1a;border:1px solid #1e3a5f;
            border-radius:10px;padding:1rem;text-align:center;">
            <div style="color:#60a5fa;font-size:0.68rem;text-transform:uppercase;
                        letter-spacing:0.1em;">SPEEDUP</div>
            <div style="color:{sc};font-size:1.5rem;font-weight:700;">{speedup}×</div>
            <div style="color:#6b7280;font-size:0.75rem;">
                {"faster" if speedup >= 1.0 else "latency change"}</div>
            </div>""", unsafe_allow_html=True)
