# services/chart_service.py
# Responsibility: all data visualisation.
# To add Plotly, Altair, or new chart types — add here only.
# All charts return io.BytesIO PNG — UI layer decides how to display.

from __future__ import annotations
import io
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import BG, CARD, RED, GREEN, AMBER, MUTED, TEXT, BRAND


def _base_fig(w=8, h=3.2):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(CARD)
    ax.tick_params(colors=TEXT, labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor(MUTED)
    return fig, ax


def _save(fig) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    buf.seek(0)
    return buf


class ChartService:

    @staticmethod
    def latency_histogram(base_lats: list[float],
                          opt_lats:  list[float] | None = None) -> io.BytesIO:
        """
        Distribution of all BENCH_ITERS latency readings.
        Shows tail behaviour — P95/P99 relative to mean.
        Overlays baseline vs optimized when both provided.
        """
        fig, ax = _base_fig(8, 3.2)
        all_lats = base_lats + (opt_lats or [])
        bins = np.linspace(min(all_lats), max(all_lats), 40)

        ax.hist(base_lats, bins=bins, alpha=0.75, color=RED,   label="Baseline",  zorder=3)
        if opt_lats:
            ax.hist(opt_lats, bins=bins, alpha=0.75, color=GREEN, label="Optimized", zorder=3)

        ax.set_xlabel("Latency (ms)", color=TEXT, fontsize=9)
        ax.set_ylabel("Count",        color=TEXT, fontsize=9)
        ax.set_title("Latency Distribution — All Iterations", color=TEXT, fontsize=10, pad=10)
        ax.grid(axis='y', color=MUTED, alpha=0.2, zorder=0)
        if opt_lats:
            ax.legend(facecolor=CARD, edgecolor=MUTED, labelcolor=TEXT, fontsize=8)
        plt.tight_layout()
        return _save(fig)

    @staticmethod
    def throughput_bars(base_fps: float, opt_fps: float, n_sessions: int) -> io.BytesIO:
        """Bar chart: single-session baseline vs N-session AeroEdge config."""
        fig, ax = _base_fig(5, 3)
        labels = ["Baseline\n(1 session)", f"AeroEdge\n({n_sessions} sessions)"]
        vals   = [base_fps, opt_fps]
        colors = [RED, GREEN]
        bars   = ax.bar(labels, vals, color=colors, width=0.5, zorder=3)

        for bar, val in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2,
                    bar.get_height() + 0.4,
                    str(val), ha='center', va='bottom',
                    color=TEXT, fontsize=11, fontweight='bold')

        ax.set_ylabel("Images / second", color=TEXT, fontsize=9)
        ax.set_title("Production Throughput",  color=TEXT, fontsize=10, pad=10)
        ax.set_ylim(0, max(vals) * 1.28)
        ax.grid(axis='y', color=MUTED, alpha=0.2, zorder=0)
        plt.tight_layout()
        return _save(fig)

    @staticmethod
    def thermal_timeline(temps: list[float]) -> io.BytesIO | None:
        """Temperature line chart during benchmark. Returns None if < 2 samples."""
        if not temps or len(temps) < 2:
            return None
        fig, ax = _base_fig(6, 2.5)
        x = list(range(len(temps)))
        ax.plot(x, temps, color=AMBER, linewidth=2, marker='o', markersize=4, zorder=3)
        ax.axhline(y=85, color=RED, linestyle='--', linewidth=1,
                   label="Throttle threshold (~85°C)")
        ax.fill_between(x, temps, alpha=0.15, color=AMBER)
        ax.set_xlabel("Sample", color=TEXT, fontsize=9)
        ax.set_ylabel("°C",     color=TEXT, fontsize=9)
        ax.set_title("CPU Temperature During Benchmark", color=TEXT, fontsize=10, pad=10)
        ax.grid(color=MUTED, alpha=0.2)
        ax.legend(facecolor=CARD, edgecolor=MUTED, labelcolor=TEXT, fontsize=8)
        plt.tight_layout()
        return _save(fig)

    @staticmethod
    def hus_breakdown_bars(breakdown: dict) -> io.BytesIO:
        """Horizontal bar chart showing each HUS component contribution."""
        fig, ax = _base_fig(7, 3)
        labels = list(breakdown.keys())
        vals   = list(breakdown.values())
        colors_b = [BRAND if i == 0 else GREEN for i in range(len(vals))]
        y = range(len(labels))
        ax.barh(list(y), vals, color=colors_b, zorder=3, height=0.6)
        ax.set_yticks(list(y))
        ax.set_yticklabels(labels, color=TEXT, fontsize=8)
        ax.set_xlabel("HUS Points", color=TEXT, fontsize=9)
        ax.set_title("HUS Score Breakdown", color=TEXT, fontsize=10, pad=10)
        ax.grid(axis='x', color=MUTED, alpha=0.2, zorder=0)
        for i, (val, yi) in enumerate(zip(vals, y)):
            ax.text(val + 0.3, yi, f"+{val}", va='center', color=TEXT, fontsize=8)
        plt.tight_layout()
        return _save(fig)
