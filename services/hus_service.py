# services/hus_service.py
# Responsibility: Hardware Utilization Score — the signature AeroEdge metric.
# To change the scoring model, change it here only.

from __future__ import annotations
from dataclasses import dataclass
from config import (HUS_BASE, HUS_SIMD, HUS_PARALLEL, HUS_ARENA,
                    HUS_NOSPIN, HUS_NPU, HUS_TPUT_SCALE, HUS_TPUT_CAP, HUS_MAX)
from services.hardware_service import HardwareProfile


@dataclass
class HUSResult:
    before:   float
    after:    float
    unlocked: float
    breakdown: dict   # for PDF + tooltip transparency


class HUSService:
    """
    HUS = composite score of how well the deployment config
    exploits available hardware capabilities.

    Baseline (35%) = what a developer gets with zero configuration.
    Each optimization we apply adds a scored component.
    Capped at 95% — theoretical maximum is never fully reached.

    Formula is intentionally transparent so judges can audit it.
    """

    @staticmethod
    def compute(hw: HardwareProfile,
                throughput_gain_pct: float) -> HUSResult:
        breakdown = {"Baseline (default ORT config)": HUS_BASE}
        score = HUS_BASE

        if hw.has_avx512 or hw.has_avx2:
            breakdown["SIMD-matched thread count"] = HUS_SIMD
            score += HUS_SIMD

        breakdown["Parallel session-per-core strategy"] = HUS_PARALLEL
        score += HUS_PARALLEL

        breakdown["Memory arena + pattern reuse"] = HUS_ARENA
        score += HUS_ARENA

        breakdown["Spinwait disabled (stable latency)"] = HUS_NOSPIN
        score += HUS_NOSPIN

        if hw.has_npu_hint:
            breakdown["Ryzen AI NPU routing available"] = HUS_NPU
            score += HUS_NPU

        tput_bonus = min(max(throughput_gain_pct, 0) / HUS_TPUT_SCALE, HUS_TPUT_CAP)
        breakdown[f"Measured throughput gain ({throughput_gain_pct:.1f}%)"] = round(tput_bonus, 1)
        score += tput_bonus

        after = round(min(score, HUS_MAX), 1)
        return HUSResult(
            before=HUS_BASE,
            after=after,
            unlocked=round(after - HUS_BASE, 1),
            breakdown=breakdown,
        )
