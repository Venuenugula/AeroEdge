# services/accuracy_service.py
# Responsibility: validate that optimization didn't break the model.
# To add PSNR, KL-divergence, or dataset-based accuracy — add here only.

from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from config import (ACC_SAMPLES,
                    ACC_COSINE_EXCELLENT, ACC_COSINE_GOOD, ACC_COSINE_ACCEPT,
                    ACC_TOP1_EXCELLENT,   ACC_TOP1_GOOD,   ACC_TOP1_ACCEPT)
from services.benchmark_service import make_session, make_dummy_inputs


@dataclass
class AccuracyResult:
    cosine_sim_pct:  float
    top1_agree_pct:  float
    max_deviation:   float
    n_samples:       int
    grade:           str
    grade_color:     str
    error:           str = ""

    @property
    def passed(self) -> bool:
        return self.grade in ("Excellent", "Good")


class AccuracyService:
    """
    Compares output distributions of baseline vs optimized model.
    No labelled dataset required — measures quantization drift only.

    Metrics:
      cosine_sim   — how parallel the output vectors are (1.0 = identical direction)
      top1_agree   — fraction of inputs where argmax prediction is unchanged
      max_deviation — worst-case L∞ difference in output logits
    """

    @staticmethod
    def validate(base_path: str, opt_path: str,
                 n_threads: int,
                 n_samples: int = ACC_SAMPLES) -> AccuracyResult:
        try:
            base_sess = make_session(base_path, n_threads)
            opt_sess  = make_session(opt_path,  n_threads)
            template  = make_dummy_inputs(base_sess)

            cosines  = []
            top1_ok  = 0
            max_devs = []

            for _ in range(n_samples):
                # New random input each sample
                inp = {k: np.random.rand(*v.shape).astype(v.dtype)
                       for k, v in template.items()}

                b_out = np.array(base_sess.run(None, inp)[0]).flatten().astype(np.float32)
                o_out = np.array(opt_sess.run(None, inp)[0]).flatten().astype(np.float32)

                # Cosine similarity
                denom = np.linalg.norm(b_out) * np.linalg.norm(o_out)
                if denom > 0:
                    cosines.append(float(np.dot(b_out, o_out) / denom))

                # Top-1 agreement
                if np.argmax(b_out) == np.argmax(o_out):
                    top1_ok += 1

                # Max absolute deviation
                max_devs.append(float(np.max(np.abs(b_out - o_out))))

            del base_sess, opt_sess

            cosine_pct = round(float(np.mean(cosines)) * 100, 2) if cosines else 0.0
            top1_pct   = round((top1_ok / n_samples) * 100,   1)
            max_dev    = round(float(np.mean(max_devs)),       4) if max_devs else 0.0

            grade, color = AccuracyService._grade(cosine_pct, top1_pct)

            return AccuracyResult(
                cosine_sim_pct=cosine_pct,
                top1_agree_pct=top1_pct,
                max_deviation=max_dev,
                n_samples=n_samples,
                grade=grade,
                grade_color=color,
            )
        except Exception as e:
            return AccuracyResult(0, 0, 0, 0, "Error", "#f87171", error=str(e))

    @staticmethod
    def _grade(cosine_pct: float, top1_pct: float) -> tuple[str, str]:
        if cosine_pct >= ACC_COSINE_EXCELLENT and top1_pct >= ACC_TOP1_EXCELLENT:
            return "Excellent", "#4ade80"
        if cosine_pct >= ACC_COSINE_GOOD and top1_pct >= ACC_TOP1_GOOD:
            return "Good", "#a3e635"
        if cosine_pct >= ACC_COSINE_ACCEPT and top1_pct >= ACC_TOP1_ACCEPT:
            return "Acceptable", "#facc15"
        return "Review Required", "#f87171"
