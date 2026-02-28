# config.py — All tuning parameters in ONE place.
# To change any threshold across the whole app, change it here.

# Benchmark
BENCH_WARMUP     = 5
BENCH_ITERS      = 200
BENCH_TPUT_SEC   = 5.0
FAST_MS_LIMIT    = 15.0   # below this, dynamic quant hurts more than it helps

# Accuracy
ACC_SAMPLES           = 50
ACC_COSINE_EXCELLENT  = 99.0
ACC_COSINE_GOOD       = 97.0
ACC_COSINE_ACCEPT     = 94.0
ACC_TOP1_EXCELLENT    = 98.0
ACC_TOP1_GOOD         = 95.0
ACC_TOP1_ACCEPT       = 90.0

# Hardware Utilization Score
HUS_BASE        = 35.0
HUS_SIMD        = 15.0
HUS_PARALLEL    = 15.0
HUS_ARENA       = 10.0
HUS_NOSPIN      =  8.0
HUS_NPU         = 10.0
HUS_TPUT_SCALE  = 10.0
HUS_TPUT_CAP    = 12.0
HUS_MAX         = 95.0

# Thermal (°C)
TEMP_WARN     = 70
TEMP_CRITICAL = 80
TEMP_THROTTLE = 85

# Cost defaults
COST_LIFE_MO  = 36
COST_ELEC     = 7.50
COST_CLOUD_1M = 7500
COST_DEVICE   = 45000
COST_TDP      = 15
COST_MO_PREDS = 1_000_000

# Chart colors
BG      = "#0a0a0f"
CARD    = "#111827"
RED     = "#f87171"
GREEN   = "#4ade80"
AMBER   = "#f59e0b"
MUTED   = "#6b7280"
TEXT    = "#f9fafb"
BRAND   = "#e30613"
BLUE    = "#60a5fa"
