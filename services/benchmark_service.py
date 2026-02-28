# services/benchmark_service.py
# Responsibility: ORT session creation and all benchmarking.
# To add TensorRT, CUDA, or CoreML providers — change make_session() only.
# To change benchmark protocol — change bench_latency() or bench_throughput() only.

from __future__ import annotations
import os, time, threading
import numpy as np
import psutil
import onnxruntime as ort
from config import BENCH_WARMUP, BENCH_ITERS, BENCH_TPUT_SEC


def make_session(path: str, n_threads: int,
                 parallel: bool = False,
                 arena:    bool = False,
                 no_spin:  bool = False) -> ort.InferenceSession:
    """
    Single factory for all ORT sessions.
    Every session in AeroEdge comes through here —
    guarantees consistent graph optimization level everywhere.
    """
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = n_threads
    opts.inter_op_num_threads = n_threads if parallel else 1
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    opts.execution_mode = (ort.ExecutionMode.ORT_PARALLEL
                           if parallel else ort.ExecutionMode.ORT_SEQUENTIAL)
    if arena:
        opts.enable_mem_pattern   = True
        opts.enable_cpu_mem_arena = True
    if no_spin:
        try:
            opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
            opts.add_session_config_entry("session.inter_op.allow_spinning", "0")
        except Exception:
            pass
    return ort.InferenceSession(path, sess_options=opts,
                                providers=["CPUExecutionProvider"])


def make_dummy_inputs(session: ort.InferenceSession) -> dict:
    dtype_map = {
        "tensor(float)":   np.float32,
        "tensor(float16)": np.float16,
        "tensor(int64)":   np.int64,
        "tensor(int32)":   np.int32,
        "tensor(uint8)":   np.uint8,
    }
    out = {}
    for inp in session.get_inputs():
        shape = [d if isinstance(d, int) and d > 0 else 1 for d in inp.shape]
        dt    = dtype_map.get(inp.type, np.float32)
        out[inp.name] = (np.zeros(shape, dtype=dt) if dt in (np.int64, np.int32)
                         else np.random.rand(*shape).astype(dt))
    return out


class BenchmarkResult:
    """Typed result object — add new metrics here without breaking callers."""
    def __init__(self, latencies: list[float], mem_delta_mb: float, iters: int):
        a = np.array(latencies)
        self.mean_ms   = round(float(np.mean(a)),           2)
        self.p50_ms    = round(float(np.percentile(a, 50)), 2)
        self.p95_ms    = round(float(np.percentile(a, 95)), 2)
        self.p99_ms    = round(float(np.percentile(a, 99)), 2)
        self.min_ms    = round(float(np.min(a)),             2)
        self.fps       = round(1000 / float(np.mean(a)),     1)
        self.mem_mb    = round(max(mem_delta_mb, 0) + 50,    1)
        self.iters     = iters
        self.raw_lats  = latencies


class ThroughputResult:
    def __init__(self, total_frames: int, n_sessions: int, duration_sec: float):
        self.fps        = round(total_frames / duration_sec, 1)
        self.total      = total_frames
        self.n_sessions = n_sessions
        self.duration   = duration_sec


class BenchmarkService:
    """Stateless benchmarking. Sessions are created and destroyed per call."""

    @staticmethod
    def bench_latency(model_path: str, n_threads: int,
                      arena: bool = False, no_spin: bool = False) -> BenchmarkResult:
        """
        Single-stream latency benchmark.
        Protocol: BENCH_WARMUP warm-up passes (discarded) + BENCH_ITERS timed passes.
        Warm-up primes CPU cache and ORT's JIT — prevents cold-start spikes polluting results.
        """
        sess  = make_session(model_path, n_threads, arena=arena, no_spin=no_spin)
        dummy = make_dummy_inputs(sess)

        for _ in range(BENCH_WARMUP):
            sess.run(None, dummy)

        proc    = psutil.Process(os.getpid())
        m0      = proc.memory_info().rss / 1024**2
        lats    = []
        for _ in range(BENCH_ITERS):
            t0 = time.perf_counter()
            sess.run(None, dummy)
            lats.append((time.perf_counter() - t0) * 1000)
        m1 = proc.memory_info().rss / 1024**2

        del sess
        return BenchmarkResult(lats, m1 - m0, BENCH_ITERS)

    @staticmethod
    def bench_throughput(model_path: str, n_cores: int,
                         optimized: bool = False,
                         duration_sec: float = BENCH_TPUT_SEC) -> ThroughputResult:
        """
        Multi-stream production throughput benchmark.

        BASELINE:   1 session · n_cores threads · sequential
                    → developer default: 1 shared session, all cores
        OPTIMIZED:  n_cores sessions · 1 thread each · arena + no-spin
                    → 1 dedicated session per physical core (production server pattern)
                    → no inter-session contention, each core works independently

        Why this works: ORT's intra-op threading uses all n_cores for each op.
        When 2 sessions compete for n_cores threads, they block each other.
        Giving each session 1 exclusive core eliminates the contention completely.
        Expected gain: ~(n_cores × single_core_fps) vs single_session_fps ≈ 1.7–1.9×
        """
        counts    = []
        stop_flag = threading.Event()

        def worker(sess: ort.InferenceSession):
            dummy = make_dummy_inputs(sess)
            count = 0
            for _ in range(3): sess.run(None, dummy)   # per-thread warm-up
            while not stop_flag.is_set():
                sess.run(None, dummy)
                count += 1
            counts.append(count)

        if optimized:
            sessions = [make_session(model_path, n_threads=1,
                                     parallel=False, arena=True, no_spin=True)
                        for _ in range(n_cores)]
        else:
            sessions = [make_session(model_path, n_threads=n_cores,
                                     parallel=False, arena=False, no_spin=False)]

        threads = [threading.Thread(target=worker, args=(s,), daemon=True)
                   for s in sessions]
        for t in threads: t.start()
        time.sleep(duration_sec)
        stop_flag.set()
        for t in threads: t.join(timeout=5)

        total = sum(counts)
        del sessions
        return ThroughputResult(total, len(sessions if not optimized else sessions), duration_sec)
