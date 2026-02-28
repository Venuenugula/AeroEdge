# services/__init__.py
# Public API — import from here, not from individual files.
# This is the contract boundary. Internal file names can change freely.

from services.hardware_service  import HardwareService,  HardwareProfile, SessionConfig
from services.benchmark_service import BenchmarkService, BenchmarkResult,  ThroughputResult, make_session
from services.optimizer_service import OptimizerService, OptimizationResult
from services.accuracy_service  import AccuracyService,  AccuracyResult
from services.hus_service       import HUSService,       HUSResult
from services.cost_service      import CostService,      CostResult
from services.chart_service     import ChartService
from services.report_service    import ReportService

__all__ = [
    "HardwareService",  "HardwareProfile",    "SessionConfig",
    "BenchmarkService", "BenchmarkResult",    "ThroughputResult", "make_session",
    "OptimizerService", "OptimizationResult",
    "AccuracyService",  "AccuracyResult",
    "HUSService",       "HUSResult",
    "CostService",      "CostResult",
    "ChartService",
    "ReportService",
]
