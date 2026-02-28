# services/hardware_service.py
# Responsibility: everything about the physical machine.
# To add GPU detection, NPU probing, NUMA — add it here only.

from __future__ import annotations
import psutil, platform
from dataclasses import dataclass, field
from config import (TEMP_WARN, TEMP_CRITICAL,
                    HUS_BASE, HUS_SIMD, HUS_PARALLEL, HUS_ARENA, HUS_NOSPIN, HUS_NPU)

try:
    import cpuinfo; _HAS_CPUINFO = True
except ImportError:
    _HAS_CPUINFO = False


@dataclass
class HardwareProfile:
    cpu_name:            str        = "Unknown CPU"
    cpu_physical_cores:  int        = 2
    cpu_logical_threads: int        = 4
    ram_total_gb:        float      = 0.0
    ram_avail_gb:        float      = 0.0
    has_avx512:          bool       = False
    has_avx2:            bool       = False
    has_avx:             bool       = False
    has_npu_hint:        bool       = False
    is_amd:              bool       = False
    is_intel:            bool       = False
    thermal_ok:          bool       = False
    temp_c:              float|None = None


@dataclass
class SessionConfig:
    intra_op_threads:   int   = 2
    execution_provider: str   = "CPUExecutionProvider"
    strategy_label:     str   = "Hardware-Matched Config"
    rationale:          list  = field(default_factory=list)


class HardwareService:
    """Stateless — call once, cache the result in st.session_state."""

    @staticmethod
    def get_profile() -> HardwareProfile:
        p = HardwareProfile()
        p.cpu_physical_cores  = psutil.cpu_count(logical=False) or 2
        p.cpu_logical_threads = psutil.cpu_count(logical=True)  or 4
        p.ram_total_gb  = round(psutil.virtual_memory().total     / 1024**3, 1)
        p.ram_avail_gb  = round(psutil.virtual_memory().available / 1024**3, 1)
        if _HAS_CPUINFO:
            try:
                info = cpuinfo.get_cpu_info()
                p.cpu_name   = info.get("brand_raw", "Unknown CPU")
                flags        = info.get("flags", [])
                p.has_avx512 = "avx512f" in flags
                p.has_avx2   = "avx2"    in flags
                p.has_avx    = "avx"     in flags
                b = p.cpu_name.lower()
                p.has_npu_hint = any(x in b for x in
                    ["ryzen ai","7940","7840","8945","hx 370","365"])
                p.is_amd   = "amd" in b or "ryzen" in b
                p.is_intel = "intel" in b
            except Exception: pass
        else:
            try:
                c = open("/proc/cpuinfo").read()
                for ln in c.splitlines():
                    if "model name" in ln.lower():
                        p.cpu_name = ln.split(":",1)[1].strip(); break
                p.has_avx512 = "avx512" in c
                p.has_avx2   = "avx2"   in c
                p.has_avx    = " avx "  in c
                b = p.cpu_name.lower()
                p.is_amd   = "amd" in b or "ryzen" in b
                p.is_intel = "intel" in b
            except Exception: pass
        try:
            t = psutil.sensors_temperatures()
            if t:
                for k in ["coretemp","k10temp","zenpower","acpitz"]:
                    if k in t and t[k]:
                        p.temp_c = round(t[k][0].current, 1)
                        p.thermal_ok = True; break
        except Exception: pass
        return p

    @staticmethod
    def get_current_temp() -> float|None:
        try:
            t = psutil.sensors_temperatures()
            if t:
                for k in ["coretemp","k10temp","zenpower","acpitz"]:
                    if k in t and t[k]:
                        return round(t[k][0].current, 1)
        except Exception: pass
        return None

    @staticmethod
    def recommend_config(p: HardwareProfile) -> SessionConfig:
        opt_t = min(p.cpu_physical_cores, 4)
        cfg   = SessionConfig(intra_op_threads=opt_t)
        r     = []
        if p.has_avx512:
            cfg.strategy_label = "AVX-512 Optimized Config"
            r.append("✅ AVX-512 — 512-bit SIMD FP32 vectorisation")
        elif p.has_avx2:
            cfg.strategy_label = "AVX2 Optimized Config"
            r.append("✅ AVX2 — 256-bit SIMD FP32 throughput")
        else:
            cfg.strategy_label = "Standard Optimized Config"
            r.append("⚠️ No AVX — INT8 reduces memory bandwidth bottleneck")
        if p.has_npu_hint:
            cfg.execution_provider = "OpenVINO (NPU)"
            cfg.strategy_label    += " + NPU"
            r.append("🚀 Ryzen AI NPU — OpenVINO routing available")
        r.append(f"🧵 {opt_t} threads (physical cores only — no HT overhead)")
        r.append(f"⚡ {p.cpu_physical_cores}-session parallel: 1 session per core")
        r.append("🧠 Memory arena + pattern reuse per session")
        r.append("🔇 Spinwait disabled for stable mobile-CPU latency")
        if p.ram_avail_gb < 2.0:
            r.append(f"⚠️ Low RAM ({p.ram_avail_gb} GB) — arena allocator critical")
        cfg.rationale = r
        return cfg

    @staticmethod
    def thermal_status(temp_c: float|None) -> dict:
        if temp_c is None:
            return {"color": "#6b7280", "label": "Sensor N/A", "level": "unknown"}
        if temp_c >= TEMP_CRITICAL:
            return {"color": "#f87171", "label": f"🌡️ {temp_c}°C ⚠️ Near throttle!", "level": "critical"}
        if temp_c >= TEMP_WARN:
            return {"color": "#f59e0b", "label": f"🌡️ {temp_c}°C — Warm", "level": "warm"}
        return {"color": "#4ade80", "label": f"🌡️ {temp_c}°C — OK", "level": "ok"}
