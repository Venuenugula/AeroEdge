# services/optimizer_service.py
# Responsibility: model optimization — quantization, graph rewriting.
# To add FP16 quantization, ONNX simplifier, or TVM compilation — add here only.

from __future__ import annotations
import os, shutil
from dataclasses import dataclass
import onnxruntime as ort
from config import FAST_MS_LIMIT

try:
    from onnxruntime.quantization import quantize_dynamic, QuantType
    import onnx
    HAS_QUANT = True
except ImportError:
    HAS_QUANT = False


@dataclass
class OptimizationResult:
    success:       bool
    strategy_used: str        # "int8_dynamic" | "graph_opt" | "none"
    output_path:   str
    original_mb:   float
    output_mb:     float
    size_drop_pct: float
    error:         str = ""

    @property
    def size_reduced(self) -> bool:
        return self.size_drop_pct > 1.0


class OptimizerService:
    """Stateless. Reads src model, writes dst model, returns result."""

    @staticmethod
    def optimize(src: str, dst: str, baseline_ms: float = 0.0) -> OptimizationResult:
        """
        Choose strategy based on measured baseline latency and available packages.

        Decision tree (explicit, auditable):
          1. onnx installed AND model slow (≥ FAST_MS_LIMIT) → INT8 dynamic quant
          2. onnx installed BUT model already fast             → graph-opt only
          3. onnx NOT installed                                → graph-opt only
        """
        orig_mb = _mb(src)

        if HAS_QUANT and baseline_ms >= FAST_MS_LIMIT:
            return OptimizerService._apply_int8(src, dst, orig_mb)
        else:
            return OptimizerService._apply_graph_opt(src, dst, orig_mb)

    @staticmethod
    def _apply_int8(src: str, dst: str, orig_mb: float) -> OptimizationResult:
        try:
            quantize_dynamic(model_input=src, model_output=dst,
                             weight_type=QuantType.QInt8)
            out_mb = _mb(dst)
            return OptimizationResult(
                success=True, strategy_used="int8_dynamic",
                output_path=dst, original_mb=orig_mb, output_mb=out_mb,
                size_drop_pct=round((1 - out_mb/orig_mb)*100, 1),
            )
        except Exception as e:
            # Fallback to graph-opt if quant fails
            res = OptimizerService._apply_graph_opt(src, dst, orig_mb)
            res.error = f"INT8 fallback (original error: {e})"
            return res

    @staticmethod
    def _apply_graph_opt(src: str, dst: str, orig_mb: float) -> OptimizationResult:
        """
        Save ORT graph-optimized model (op fusion, constant folding).
        Falls back to plain copy if ORT version doesn't support filepath export.
        """
        try:
            opts = ort.SessionOptions()
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            opts.optimized_model_filepath  = dst
            _ = ort.InferenceSession(src, sess_options=opts,
                                     providers=["CPUExecutionProvider"])
            if not os.path.exists(dst):
                shutil.copy(src, dst)
        except Exception:
            shutil.copy(src, dst)

        out_mb = _mb(dst)
        return OptimizationResult(
            success=True, strategy_used="graph_opt",
            output_path=dst, original_mb=orig_mb, output_mb=out_mb,
            size_drop_pct=round((1 - out_mb/orig_mb)*100, 1),
        )

    @staticmethod
    def has_quantization() -> bool:
        return HAS_QUANT

    @staticmethod
    def quantization_status() -> str:
        if HAS_QUANT:
            return "✅ onnx installed — INT8 quantization enabled"
        return "⚠️ pip install onnx  →  enables INT8 weight compression"


def _mb(path: str) -> float:
    return round(os.path.getsize(path) / 1024**2, 2)
