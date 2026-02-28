# ui/steps/step2_baseline.py
# Renders Step 2: baseline latency benchmark.
# Calls:  BenchmarkService.bench_latency()
# Returns: BenchmarkResult (stored in session_state by main.py)

import streamlit as st
from services import BenchmarkService, BenchmarkResult, HardwareProfile, SessionConfig, ChartService, HardwareService
from ui.components import section_header, metric_card, thermal_badge


def render(model_path: str, hw: HardwareProfile, cfg: SessionConfig) -> BenchmarkResult:
    section_header("📊 Step 2 — Baseline Latency Benchmark")
    st.caption(
        f"Default session config · sequential · {cfg.intra_op_threads} threads · "
        f"5 warm-up + 200 timed iterations"
    )

    temp_before = HardwareService.get_current_temp()

    with st.spinner("Benchmarking baseline..."):
        result = BenchmarkService.bench_latency(
            model_path, cfg.intra_op_threads, arena=False, no_spin=False
        )

    temp_after = HardwareService.get_current_temp()

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: metric_card("Mean Latency", f"{result.mean_ms} ms")
    with c2: metric_card("P95 Latency",  f"{result.p95_ms} ms")
    with c3: metric_card("P99 Latency",  f"{result.p99_ms} ms")
    with c4: metric_card("Throughput",   f"{result.fps} FPS")
    with c5: metric_card("Memory",       f"{result.mem_mb} MB")

    # Thermal delta
    if temp_before and temp_after:
        delta = round(temp_after - temp_before, 1)
        warn  = temp_after > 80
        st.markdown(
            f'<div style="margin-top:0.5rem;">'
            f'{thermal_badge(temp_after, warn)}'
            f'<span style="color:#6b7280;font-size:0.78rem;margin-left:8px;">'
            f'Δ +{delta}°C during baseline</span></div>',
            unsafe_allow_html=True
        )

    # Latency distribution chart
    with st.expander("📈 Latency distribution — all 200 iterations", expanded=False):
        img = ChartService.latency_histogram(result.raw_lats)
        st.image(img, use_container_width=True)
        tail_ratio = round(result.p99_ms / result.mean_ms, 2)
        st.caption(
            f"Mean {result.mean_ms}ms · P95 {result.p95_ms}ms · "
            f"P99 {result.p99_ms}ms · Min {result.min_ms}ms · "
            f"Tail ratio P99/mean: {tail_ratio}×"
        )

    return result
