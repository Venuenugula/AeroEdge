# ⚡ AeroEdge — Adaptive AI Deployment Optimizer

> **AMD Slingshot Hackathon Demo**
> *"You already own the hardware. You're just not using it."*

AeroEdge reads your hardware, generates the exact ONNX Runtime session config your CPU needs, benchmarks real production throughput, validates quantization accuracy, and produces a take-away PDF report — automatically, with zero MLOps expertise required.

---

## Table of Contents

- [What It Does](#what-it-does)
- [The Problem](#the-problem)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Architecture](#architecture)
- [The 8-Step Pipeline](#the-8-step-pipeline)
- [Services Reference](#services-reference)
- [Configuration](#configuration)
- [How to Extend](#how-to-extend)
- [Hardware Utilization Score](#hardware-utilization-score)
- [Cost Intelligence Formula](#cost-intelligence-formula)
- [Accuracy Validation Method](#accuracy-validation-method)
- [Supported Hardware](#supported-hardware)
- [Requirements](#requirements)
- [Known Limitations](#known-limitations)

---

## What It Does

| Step | What AeroEdge does |
|------|--------------------|
| 🔬 Fingerprint | Detects CPU, SIMD width (AVX-512 / AVX2 / AVX), RAM, NPU hint, live temperature |
| 📊 Baseline | Benchmarks the model with default ORT config (200 iterations, 5 warm-up) |
| ⚙️ Optimize | Applies INT8 dynamic quantization (if `onnx` installed) or graph optimization |
| 🎯 Validate | Runs 50 random inputs through both models, checks cosine similarity + Top-1 agreement |
| 🏭 Throughput | Benchmarks concurrent sessions — measures real production images/sec under load |
| ⚙️ Config | Generates the exact 8-line ORT session config for your CPU — copy-paste ready |
| 🎯 HUS | Scores configuration quality from 0–95% (Hardware Utilization Score) |
| 💰 Cost | Calculates cloud vs local cost with transparent, auditable formula |
| 📄 Report | Generates a downloadable PDF report with all results |

---

## The Problem

An MSME deploying a vision model writes:

```python
session = ort.InferenceSession("model.onnx")
```

This leaves significant performance on the table. Correctly configuring ORT requires knowledge of:
- Physical vs logical core counts (hyperthreading hurts inference)
- SIMD width matching for thread allocation
- Memory arena allocators vs per-call malloc
- Spinwait behaviour on mobile/low-TDP CPUs
- Session-per-core vs shared-session architecture for multi-client serving

An MLOps engineer charges ₹80,000–₹2,00,000 to know this. **AeroEdge generates the correct config in 30 seconds.**

---

## Quick Start

### 1. Install dependencies

```bash
pip install streamlit onnxruntime onnx psutil py-cpuinfo numpy matplotlib pandas reportlab
```

### 2. Download a test model

```bash
# ResNet-50 — recommended for demo (shows throughput gains clearly)
wget https://github.com/onnx/models/raw/main/validated/vision/classification/resnet/model/resnet50-v2-7.onnx

# MobileNetV2 — lighter, faster baseline
wget https://github.com/onnx/models/raw/main/validated/vision/classification/mobilenet/model/mobilenetv2-10.onnx
```

### 3. Run

```bash
streamlit run main.py
```

Open `http://localhost:8501`, drag-and-drop your `.onnx` file, and watch the pipeline run.

---

## Project Structure

```
aeroedge/
│
├── main.py                      # Entry point — pure orchestrator, zero business logic
├── config.py                    # All tuning parameters in one place
├── requirements.txt
│
├── services/                    # ALL business logic
│   ├── __init__.py              # Clean public API — import from here
│   ├── hardware_service.py      # CPU fingerprint, SIMD detection, thermal reads
│   ├── benchmark_service.py     # ORT session factory, latency bench, throughput bench
│   ├── optimizer_service.py     # INT8 quantization, graph optimization
│   ├── accuracy_service.py      # Post-quantization accuracy drift validation
│   ├── hus_service.py           # Hardware Utilization Score calculation
│   ├── cost_service.py          # Cloud vs local cost intelligence
│   ├── chart_service.py         # All matplotlib charts (dark theme)
│   └── report_service.py        # PDF report generation
│
└── ui/                          # ALL presentation
    ├── __init__.py
    ├── components.py            # Reusable widgets: cards, gauges, badges, bars
    ├── sidebar.py               # Hardware profile + strategy sidebar
    └── steps/                   # One file per pipeline step
        ├── __init__.py
        ├── step1_fingerprint.py
        ├── step2_baseline.py
        ├── step3_optimize.py
        ├── step4_throughput.py
        ├── step5_config.py
        ├── step6_hus.py
        ├── step7_cost.py
        └── step8_download.py
```

---

## Architecture

AeroEdge is built as a **service-oriented monolith** — a single process where every concern is cleanly separated into its own module with a typed interface.

```
┌─────────────────────────────────────────────────────┐
│                     main.py                         │
│         (pure orchestrator — no logic here)         │
└──────────┬──────────────────────────┬───────────────┘
           │                          │
     ┌─────▼──────┐            ┌──────▼──────┐
     │  services/ │            │     ui/     │
     │            │            │             │
     │ hardware   │◄──────────►│  sidebar    │
     │ benchmark  │            │  components │
     │ optimizer  │            │  steps/     │
     │ accuracy   │            │   step1..8  │
     │ hus        │            └─────────────┘
     │ cost       │
     │ charts     │
     │ report     │
     └────────────┘
           │
     ┌─────▼──────┐
     │  config.py │
     │ (constants)│
     └────────────┘
```

**Design rules:**
- `services/` never imports from `ui/` — business logic has no UI dependency
- `ui/` calls services but never contains business logic
- `main.py` never contains logic — it only wires steps together
- `config.py` is imported by everyone — change a number once, it applies everywhere

---

## The 8-Step Pipeline

### Step 1 — Hardware Fingerprint
Detects CPU model, physical/logical core count, SIMD capability (AVX-512 / AVX2 / AVX), available RAM, Ryzen AI NPU hint, and live CPU temperature. Produces a `HardwareProfile` dataclass consumed by all subsequent steps.

### Step 2 — Baseline Latency Benchmark
Runs 5 warm-up iterations (discarded — primes CPU cache and ORT JIT) followed by 200 timed iterations using a default ORT session. Records mean, P50, P95, P99, and min latency, plus memory delta. Shows a latency distribution histogram so tail behaviour is visible.

### Step 3 — Optimization + Accuracy Validation
**Quantization strategy selection:**
- Model baseline ≥ 15ms AND `onnx` installed → INT8 dynamic quantization (weights 32-bit → 8-bit, activations remain FP32)
- Model baseline < 15ms → graph optimization only (AVX-512 CPUs are already near peak at batch=1; dynamic quant adds dequantize overhead that hurts latency)
- `onnx` not installed → graph optimization only

**Accuracy validation** runs 50 random inputs through both models and measures cosine similarity of output logits and Top-1 prediction agreement. No labelled dataset required — measures quantization drift, not absolute accuracy.

### Step 4 — Production Throughput Benchmark
Simulates a real deployment scenario (factory line, API server, diagnostic kiosk) with concurrent inference requests.

- **Baseline:** 1 session, all physical cores, sequential — developer default
- **Optimized:** 1 session per physical core, 1 thread each, arena allocator + spinwait disabled

Why this works: when 2 sessions share N threads, they block each other on every op. Giving each session 1 exclusive core eliminates contention. Expected gain on a 2-core CPU: ~1.7× total throughput.

### Step 5 — Generated Deployment Configuration
Produces the exact ORT session config for the detected hardware — copy-paste ready. Includes inline comments explaining *why* each setting was chosen.

### Step 6 — Hardware Utilization Score (HUS)
Composite score (0–95%) of configuration quality. See [HUS section](#hardware-utilization-score) below.

### Step 7 — Cost Intelligence Report
Transparent cloud vs local cost comparison with auditable formula. See [formula section](#cost-intelligence-formula) below.

### Step 8 — Downloads
- Optimized model (`.onnx`) — INT8 quantized or graph-optimized
- PDF report — full analysis with hardware profile, benchmark tables, accuracy results, HUS, cost breakdown, and generated config

---

## Services Reference

### `HardwareService`
```python
from services import HardwareService

hw  = HardwareService.get_profile()        # → HardwareProfile
cfg = HardwareService.recommend_config(hw)  # → SessionConfig
tmp = HardwareService.get_current_temp()    # → float | None  (live read)
```

### `BenchmarkService`
```python
from services import BenchmarkService

result = BenchmarkService.bench_latency(model_path, n_threads)
# → BenchmarkResult: mean_ms, p95_ms, p99_ms, fps, mem_mb, raw_lats

tput = BenchmarkService.bench_throughput(model_path, n_cores, optimized=True)
# → ThroughputResult: fps, total, n_sessions
```

### `OptimizerService`
```python
from services import OptimizerService

result = OptimizerService.optimize(src, dst, baseline_ms=42.0)
# → OptimizationResult: success, strategy_used, output_mb, size_drop_pct
```

### `AccuracyService`
```python
from services import AccuracyService

acc = AccuracyService.validate(base_path, opt_path, n_threads, n_samples=50)
# → AccuracyResult: cosine_sim_pct, top1_agree_pct, max_deviation, grade
```

### `HUSService`
```python
from services import HUSService

hus = HUSService.compute(hw, throughput_gain_pct=35.0)
# → HUSResult: before, after, unlocked, breakdown
```

### `CostService`
```python
from services import CostService

cr = CostService.compute(mean_ms, tdp_watts, elec_per_kwh,
                          device_cost, cloud_per_1m, mo_preds)
# → CostResult: mo_local, mo_cloud, annual, breakeven_mo
```

### `ChartService`
```python
from services import ChartService

buf = ChartService.latency_histogram(base_lats, opt_lats)   # → io.BytesIO PNG
buf = ChartService.throughput_bars(base_fps, opt_fps, n)    # → io.BytesIO PNG
buf = ChartService.thermal_timeline(temps)                  # → io.BytesIO PNG | None
buf = ChartService.hus_breakdown_bars(breakdown_dict)       # → io.BytesIO PNG
```

### `ReportService`
```python
from services import ReportService

pdf = ReportService.generate(data_dict)   # → io.BytesIO PDF
```

---

## Configuration

All tuning parameters live in `config.py`. Change a value once — it applies everywhere.

| Parameter | Default | Meaning |
|-----------|---------|---------|
| `BENCH_WARMUP` | `5` | Warm-up iterations before timing starts |
| `BENCH_ITERS` | `200` | Timed inference iterations |
| `BENCH_TPUT_SEC` | `5.0` | Duration of throughput benchmark (seconds) |
| `FAST_MS_LIMIT` | `15.0` | Below this ms, skip dynamic quantization |
| `ACC_SAMPLES` | `50` | Random inputs for accuracy validation |
| `ACC_COSINE_EXCELLENT` | `99.0` | Cosine sim % threshold for Excellent grade |
| `HUS_BASE` | `35.0` | Baseline HUS score (default ORT config) |
| `HUS_MAX` | `95.0` | Maximum achievable HUS score |
| `TEMP_WARN` | `70` | °C threshold for warm thermal badge |
| `TEMP_CRITICAL` | `80` | °C threshold for critical thermal warning |
| `COST_LIFE_MO` | `36` | Device lifetime in months (for amortisation) |

---

## How to Extend

**Add a new pipeline step:**
1. Create `ui/steps/stepN_name.py` with a `render()` function
2. Add one import and one call in `main.py`
3. Done — no other file changes needed

**Add a new hardware detection feature (e.g. GPU):**
- Edit `services/hardware_service.py` only
- Add a field to `HardwareProfile` dataclass
- Reference it in `recommend_config()` if it affects ORT config

**Add a new ORT execution provider (e.g. TensorRT, CUDA):**
- Edit `services/benchmark_service.py` → `make_session()` only
- Pass provider name through `SessionConfig.execution_provider`

**Add a new chart type:**
- Edit `services/chart_service.py` only
- Add a `@staticmethod` method returning `io.BytesIO`
- Call it from the relevant step file

**Add FP16 or static INT8 quantization:**
- Edit `services/optimizer_service.py` → `optimize()` decision tree
- Add a new `_apply_fp16()` or `_apply_static_int8()` private method

**Change cost formula (e.g. add maintenance costs):**
- Edit `services/cost_service.py` → `compute()` only
- Add the new variable to the returned `assumptions` dict for transparency

**Add HTML or Excel export:**
- Add a new method to `services/report_service.py`
- Call it from `ui/steps/step8_download.py`

---

## Hardware Utilization Score

HUS is a composite score (0–95%) measuring how well a deployment configuration exploits the available hardware. It is **not** a speedup ratio — it measures *configuration quality*, independently of whether the model itself benefits from optimization.

**Scoring breakdown:**

| Component | Points | Condition |
|-----------|--------|-----------|
| Baseline (default ORT) | 35 | Always — represents zero-configuration starting point |
| SIMD-matched thread count | +15 | AVX-512 or AVX2 detected |
| Parallel session-per-core | +15 | Always applied by AeroEdge |
| Memory arena + pattern reuse | +10 | Always applied |
| Spinwait disabled | +8 | Always applied |
| Ryzen AI NPU routing | +10 | NPU hint detected in CPU brand |
| Measured throughput gain | 0–12 | `gain_pct / 10`, capped at 12 |
| **Maximum achievable** | **95** | Capped — theoretical max is never reached |

**Why 35% baseline?** A developer who runs `ort.InferenceSession("model.onnx")` with no options gets sequential execution, no arena allocator, default spinwait, and arbitrary thread count. This represents a real, common starting point — not a strawman.

---

## Cost Intelligence Formula

```
Cost per 1M predictions
  = amortisation_per_1M  +  electricity_per_1M

amortisation_per_1M
  = (device_cost ÷ lifetime_predictions) × 1,000,000
  where lifetime_predictions = monthly_predictions × device_life_months

electricity_per_1M
  = (₹/kWh) × (TDP_watts ÷ 1000) × (inference_hours_per_1M)
  where inference_hours_per_1M = (mean_ms ÷ 1000) × 1,000,000 ÷ 3600
```

Every variable is user-adjustable via sliders. All assumptions are shown in an expandable table. No hidden parameters.

---

## Accuracy Validation Method

AeroEdge measures **quantization drift** — how much the optimized model's outputs differ from the original — using three metrics on 50 random inputs:

**Cosine Similarity** — measures the angle between output logit vectors:
```
cos_sim = dot(base_output, opt_output) / (‖base‖ × ‖opt‖)
```
A score of 100% means the output distributions are identical in direction. A score ≥ 99% is graded Excellent.

**Top-1 Agreement** — fraction of inputs where `argmax(base_output) == argmax(opt_output)`. A score ≥ 98% is graded Excellent.

**Max Deviation** — the worst-case L∞ difference: `max(|base_output − opt_output|)`. Reported for transparency.

**Grade thresholds:**

| Grade | Cosine Sim | Top-1 Agreement |
|-------|-----------|-----------------|
| Excellent | ≥ 99.0% | ≥ 98.0% |
| Good | ≥ 97.0% | ≥ 95.0% |
| Acceptable | ≥ 94.0% | ≥ 90.0% |
| Review Required | < 94.0% | < 90.0% |

> **Note:** This validation uses random inputs, not your production data distribution. Always run on your own holdout set before deploying to production.

---

## Supported Hardware

| Hardware | Support |
|----------|---------|
| Intel (AVX-512) | ✅ Full — AVX-512 config applied |
| Intel (AVX2) | ✅ Full — AVX2 config applied |
| AMD Ryzen (AVX2) | ✅ Full — AVX2 config applied |
| AMD Ryzen AI (NPU) | ✅ Detected — OpenVINO provider suggested |
| Any x86-64 with AVX | ✅ Base config applied |
| ARM / Apple Silicon | ⚠️ Thermal sensors may not read; config still generated |
| NVIDIA GPU | ⚠️ Detected via ORT providers; CUDA provider not yet auto-configured |

---

## Requirements

```
streamlit>=1.32.0
onnxruntime>=1.17.0
onnx>=1.15.0           # optional — enables INT8 quantization
psutil>=5.9.0
py-cpuinfo>=9.0.0
numpy>=1.24.0
matplotlib>=3.7.0
pandas>=2.0.0
reportlab>=4.0.0       # optional — enables PDF report
```

**Minimum required** (quantization and PDF disabled):
```
streamlit onnxruntime psutil numpy matplotlib pandas
```

---

## Known Limitations

**Dynamic quantization on AVX-512 CPUs**
Dynamic INT8 quantization is skipped for models with baseline latency < 15ms on AVX-512 hardware (like the i3-1115G4 Tiger Lake). At this speed, the per-op dequantize overhead added by dynamic quant exceeds the memory bandwidth savings. Graph optimization is applied instead. This threshold is configurable via `FAST_MS_LIMIT` in `config.py`.

**Throughput gains depend on model topology**
ResNet-style sequential models see moderate throughput gains (~1.5–1.8×) from the session-per-core strategy. Models with more graph-level parallelism (e.g. EfficientDet) may see higher gains. Models where a single op dominates (e.g. a 1-layer MLP) will see near-linear scaling.

**Accuracy validation uses random inputs**
The cosine similarity and Top-1 agreement scores are computed on random float tensors, not your production data distribution. They measure quantization drift, not absolute accuracy on your task. Always validate on your own dataset before production deployment.

**Temperature sensors**
Thermal reads use `psutil.sensors_temperatures()`. On Windows and some laptops, sensors may not be exposed. The app degrades gracefully — thermal badges show "N/A" and benchmarks continue normally.

---

## Team

Built for the **AMD Slingshot Hackathon** — demonstrating that edge AI deployment expertise should be accessible to every MSME, not just enterprises with dedicated MLOps teams.

---

*⚡ AeroEdge v3 — AMD Slingshot Hackathon*
