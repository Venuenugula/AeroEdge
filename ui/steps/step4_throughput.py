# ui/steps/step4_throughput.py
# Renders Step 4: multi-stream production throughput benchmark.
# Calls:  BenchmarkService.bench_throughput()
# Returns: (tps_base, tps_opt, n_sessions, gain_pct)

import streamlit as st
from services import BenchmarkService, ThroughputResult, HardwareProfile, HardwareService, ChartService
from ui.components import section_header, thermal_badge
from config import BENCH_TPUT_SEC


def render(model_path: str,
           hw: HardwareProfile,
           temp_before_bench: float | None
           ) -> tuple[float, float, int, float]:
    section_header("🏭 Step 4 — Production Throughput Benchmark")

    st.info(
        "**Why throughput?** Real deployments — factory lines, API servers, kiosks — "
        "serve concurrent requests, not one frame at a time. "
        "AeroEdge benchmarks **images/second under real concurrent load.**"
    )

    n_cores  = hw.cpu_physical_cores
    duration = BENCH_TPUT_SEC

    st.markdown(f"""
    <div style="background:#111827;border:1px solid #374151;border-radius:10px;
                padding:1rem;margin-bottom:1rem;font-size:0.83rem;
                color:#9ca3af;line-height:1.8;">
      <b style="color:#d1d5db;">Baseline:</b>
        1 session · {n_cores} threads · sequential · default config<br>
      <b style="color:#d1d5db;">Optimized:</b>
        {n_cores} sessions · 1 thread each · 1 per physical core · arena + no-spin<br>
      <b style="color:#d1d5db;">Protocol:</b>
        {int(duration)}s sustained load · measure total images/sec across all sessions
    </div>""", unsafe_allow_html=True)

    col_b, col_o = st.columns(2)

    with col_b:
        with st.spinner(f"Baseline: 1 session × {int(duration)}s..."):
            base_r: ThroughputResult = BenchmarkService.bench_throughput(
                model_path, n_cores, optimized=False, duration_sec=duration)
        st.markdown(f"""
        <div style="background:#1a0a0a;border:1px solid #7f1d1d;border-radius:12px;
                    padding:1.5rem;text-align:center;">
          <div style="color:#f87171;font-size:0.68rem;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:8px;">BEFORE · Default Config</div>
          <div style="color:#fca5a5;font-size:2.5rem;font-weight:800;line-height:1;">
            {base_r.fps}</div>
          <div style="color:#9ca3af;font-size:0.9rem;margin-top:4px;">images / second</div>
          <div style="color:#6b7280;font-size:0.75rem;margin-top:6px;">
            1 session · {base_r.total} frames in {int(duration)}s</div>
        </div>""", unsafe_allow_html=True)

    with col_o:
        with st.spinner(f"Optimized: {n_cores} sessions × {int(duration)}s..."):
            opt_r: ThroughputResult = BenchmarkService.bench_throughput(
                model_path, n_cores, optimized=True, duration_sec=duration)
        st.markdown(f"""
        <div style="background:#0a1a0a;border:1px solid #14532d;border-radius:12px;
                    padding:1.5rem;text-align:center;">
          <div style="color:#4ade80;font-size:0.68rem;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:8px;">AFTER · AeroEdge Config</div>
          <div style="color:#86efac;font-size:2.5rem;font-weight:800;line-height:1;">
            {opt_r.fps}</div>
          <div style="color:#9ca3af;font-size:0.9rem;margin-top:4px;">images / second</div>
          <div style="color:#6b7280;font-size:0.75rem;margin-top:6px;">
            {opt_r.n_sessions} sessions · {opt_r.total} frames in {int(duration)}s</div>
        </div>""", unsafe_allow_html=True)

    # Gain summary
    gain_pct  = round((opt_r.fps - base_r.fps) / max(base_r.fps, 1) * 100, 1)
    gain_abs  = round(opt_r.fps - base_r.fps, 1)
    improved  = gain_pct > 0
    gain_col  = "#4ade80" if improved else "#f87171"

    st.markdown(f"""
    <div style="background:#111827;
                border:1px solid {'#14532d' if improved else '#374151'};
                border-radius:12px;padding:1.5rem;margin-top:1rem;text-align:center;">
      <div style="font-size:2.8rem;font-weight:800;color:{gain_col};line-height:1;">
        {'+' if improved else ''}{gain_pct}%
      </div>
      <div style="color:#d1d5db;font-size:1rem;margin-top:6px;font-weight:600;">
        throughput improvement under concurrent production load
      </div>
      <div style="color:#6b7280;font-size:0.83rem;margin-top:4px;">
        {gain_abs:+.1f} img/s ·
        1-session baseline → {opt_r.n_sessions}-session AeroEdge · {int(duration)}s sustained
      </div>
    </div>""", unsafe_allow_html=True)

    # Bar chart
    chart = ChartService.throughput_bars(base_r.fps, opt_r.fps, opt_r.n_sessions)
    st.image(chart, width=420)

    # Thermal post-throughput
    temp_now = HardwareService.get_current_temp()
    if temp_now:
        delta_total = round(temp_now - (temp_before_bench or temp_now), 1)
        warn = temp_now > 80
        st.markdown(
            f'<div style="margin-top:0.5rem;">'
            f'{thermal_badge(temp_now, warn)}'
            f'<span style="color:#6b7280;font-size:0.78rem;margin-left:8px;">'
            f'Δ +{delta_total}°C total · '
            f'{"⚠️ Throttle risk — AeroEdge no-spin config reduces CPU burn" if warn else "Healthy temperature"}'
            f'</span></div>',
            unsafe_allow_html=True
        )

    return base_r.fps, opt_r.fps, opt_r.n_sessions, gain_pct
