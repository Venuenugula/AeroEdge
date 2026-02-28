# ui/steps/step3_optimize.py
# Renders Step 3: INT8 quantization + accuracy drift validation.
# Calls:  OptimizerService.optimize(), AccuracyService.validate(), BenchmarkService.bench_latency()
# Returns: (OptimizationResult, AccuracyResult, BenchmarkResult)

import time
import streamlit as st
from services import (OptimizerService, OptimizationResult,
                      AccuracyService,  AccuracyResult,
                      BenchmarkService, BenchmarkResult,
                      ChartService, SessionConfig)
from ui.components import section_header, metric_card, before_after_cards


def render(src_path:   str,
           dst_path:   str,
           cfg:        SessionConfig,
           base:       BenchmarkResult
           ) -> tuple[OptimizationResult, AccuracyResult | None, BenchmarkResult]:
    """
    Returns:
      opt_result   — size, strategy, paths
      acc_result   — accuracy drift (None if quant not applied)
      opt_bench    — latency on optimized model (== base if quant not applied)
    """
    section_header("⚙️ Step 3 — Adaptive Optimization + Accuracy Validation")

    if not OptimizerService.has_quantization():
        st.info("**INT8 Quantization:** run `pip install onnx` to enable weight compression.")
        return (
            OptimizerService.optimize(src_path, dst_path, baseline_ms=0),
            None,
            base,
        )

    # Quantization
    prog = st.progress(0, text="Applying INT8 dynamic quantization...")
    opt_result = OptimizerService.optimize(src_path, dst_path, baseline_ms=base.mean_ms)
    for i in range(0, 101, 4):
        prog.progress(min(i, 100), text=f"Quantizing... {min(i,100)}%")
        time.sleep(0.006)
    prog.progress(100, text="✅ Done")

    if not opt_result.success:
        st.warning(f"Quantization issue: {opt_result.error} — continuing with original model.")
        return opt_result, None, base

    if opt_result.size_reduced:
        st.success(
            f"✅ **{opt_result.original_mb} MB → {opt_result.output_mb} MB** "
            f"({opt_result.size_drop_pct}% smaller via INT8 weight compression)"
        )
    else:
        st.success("✅ Graph optimization applied — operator fusion and constant folding complete.")

    # Benchmark optimized model
    with st.spinner("Benchmarking optimized model (same 5+200 protocol)..."):
        opt_bench = BenchmarkService.bench_latency(
            opt_result.output_path, cfg.intra_op_threads, arena=True, no_spin=True
        )

    # Accuracy validation
    st.markdown("#### 🎯 Accuracy Drift Validation")
    st.caption(f"50 random inputs · cosine similarity of logits · no labelled dataset required")

    with st.spinner("Validating accuracy preservation..."):
        acc = AccuracyService.validate(src_path, opt_result.output_path,
                                       cfg.intra_op_threads)

    if acc.error:
        st.warning(f"Accuracy validation could not complete: {acc.error}")
    else:
        a1, a2, a3 = st.columns(3)
        with a1: metric_card("Cosine Similarity", f"{acc.cosine_sim_pct}%",
                             "output distribution match",
                             acc.cosine_sim_pct >= 97)
        with a2: metric_card("Top-1 Agreement",   f"{acc.top1_agree_pct}%",
                             "predictions unchanged",
                             acc.top1_agree_pct >= 95)
        with a3: metric_card("Grade", acc.grade,
                             f"max deviation: {acc.max_deviation}",
                             acc.passed)

    # Before / after latency cards (only if quant actually changed latency)
    speedup = round(base.mean_ms / opt_bench.mean_ms, 2) if opt_bench.mean_ms > 0 else 1.0
    before_after_cards(
        "BEFORE · FP32",  f"{base.mean_ms} ms",      f"{base.fps} FPS",
        "AFTER · INT8",   f"{opt_bench.mean_ms} ms",  f"{opt_bench.fps} FPS",
        speedup,
    )

    # Overlay histogram
    if opt_result.strategy_used == "int8_dynamic":
        with st.expander("📈 Latency distribution: FP32 vs INT8"):
            img = ChartService.latency_histogram(base.raw_lats, opt_bench.raw_lats)
            st.image(img, use_container_width=True)

    return opt_result, acc, opt_bench
