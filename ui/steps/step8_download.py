# ui/steps/step8_download.py
# Renders Step 8: download optimized model + PDF report.
# Calls:  ReportService.generate()

import streamlit as st
from services import (ReportService, HardwareProfile, SessionConfig,
                      BenchmarkResult, OptimizationResult, AccuracyResult,
                      HUSResult, CostResult)
from ui.components import section_header


def render(model_name:   str,
           opt_result:   OptimizationResult,
           hw:           HardwareProfile,
           cfg:          SessionConfig,
           base:         BenchmarkResult,
           opt_bench:    BenchmarkResult,
           tps_base:     float,
           tps_opt:      float,
           n_sessions:   int,
           hus:          HUSResult,
           cr:           CostResult,
           acc:          AccuracyResult | None,
           config_code:  str):

    section_header("📦 Step 8 — Download")

    # Read optimized model bytes
    with open(opt_result.output_path, "rb") as f:
        model_bytes = f.read()

    suffix   = "_int8_aeroedge.onnx" if opt_result.strategy_used == "int8_dynamic" else "_aeroedge.onnx"
    out_name = model_name.replace(".onnx", suffix)

    col_model, col_pdf = st.columns(2)

    with col_model:
        st.download_button(
            label=f"⬇️  Download {out_name}",
            data=model_bytes,
            file_name=out_name,
            mime="application/octet-stream",
            use_container_width=True,
        )
        caption = (f"{opt_result.output_mb} MB · INT8 quantized "
                   f"({opt_result.size_drop_pct}% smaller)"
                   if opt_result.strategy_used == "int8_dynamic"
                   else f"{opt_result.output_mb} MB · graph optimized")
        st.caption(caption)

    with col_pdf:
        if ReportService.available():
            pdf_data = ReportService.generate({
                "hw":           hw,
                "cfg":          cfg,
                "base":         base,
                "opt":          opt_bench,
                "tps_base":     tps_base,
                "tps_opt":      tps_opt,
                "n_sessions":   n_sessions,
                "hus":          hus,
                "cr":           cr,
                "acc":          acc,
                "model_name":   model_name,
                "base_mb":      opt_result.original_mb,
                "opt_mb":       opt_result.output_mb,
                "quant_applied": opt_result.strategy_used == "int8_dynamic",
                "config_code":  config_code,
            })
            if pdf_data:
                pdf_name = f"aeroedge_report_{model_name.replace('.onnx','')}.pdf"
                st.download_button(
                    label="📄  Download PDF Report",
                    data=pdf_data,
                    file_name=pdf_name,
                    mime="application/pdf",
                    use_container_width=True,
                )
                st.caption("Full analysis · hardware profile · config · cost · accuracy")
        else:
            st.info("`pip install reportlab` → enables PDF report export")

    # Accuracy reminder
    if opt_result.strategy_used == "int8_dynamic":
        st.info(
            "**Production checklist before deploying INT8 model:**\n"
            "- ✅ Accuracy validated via cosine similarity (above)\n"
            "- ⬜ Run on your own holdout / validation set\n"
            "- ⬜ A/B test vs FP32 baseline on 1% of live traffic before full rollout"
        )
