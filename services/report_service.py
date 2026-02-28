# services/report_service.py
# Responsibility: PDF report generation.
# To add HTML export, Excel, or PPTX — add new methods here only.

from __future__ import annotations
import io, datetime
from config import BRAND

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Table, TableStyle, HRFlowable)
    HAS_PDF = True
except ImportError:
    HAS_PDF = False


class ReportService:

    @staticmethod
    def available() -> bool:
        return HAS_PDF

    @staticmethod
    def status() -> str:
        return ("✅ reportlab installed — PDF export enabled"
                if HAS_PDF else "⚠️ pip install reportlab  →  enables PDF export")

    @staticmethod
    def generate(data: dict) -> io.BytesIO | None:
        """
        data keys:
          hw, cfg, base, opt, tps_base, tps_opt, n_sessions,
          hus, cr, acc, model_name, base_mb, opt_mb,
          quant_applied, config_code
        """
        if not HAS_PDF:
            return None
        return ReportService._build_pdf(data)

    @staticmethod
    def _build_pdf(d: dict) -> io.BytesIO:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                rightMargin=20*mm, leftMargin=20*mm,
                                topMargin=18*mm, bottomMargin=18*mm)
        S = getSampleStyleSheet()

        def style(name, **kw):
            return ParagraphStyle(name, parent=S["Normal"], **kw)

        title_s  = style("T", fontSize=22, textColor=colors.HexColor(BRAND),
                         spaceAfter=4, fontName="Helvetica-Bold")
        sub_s    = style("S", fontSize=10, textColor=colors.HexColor("#6b7280"),
                         spaceAfter=12)
        h2_s     = style("H2", fontSize=13, textColor=colors.HexColor("#111827"),
                         spaceBefore=14, spaceAfter=6, fontName="Helvetica-Bold")
        body_s   = style("B", fontSize=9, textColor=colors.HexColor("#374151"), leading=14)
        code_s   = style("C", fontSize=7.5, fontName="Courier",
                         textColor=colors.HexColor("#1f2937"),
                         backColor=colors.HexColor("#f3f4f6"),
                         leading=12, leftIndent=8, rightIndent=8,
                         spaceBefore=2, spaceAfter=2)
        foot_s   = style("F", fontSize=8, textColor=colors.HexColor("#9ca3af"),
                         alignment=TA_CENTER)

        def tbl(rows, widths=None):
            t = Table(rows, colWidths=widths)
            t.setStyle(TableStyle([
                ("FONTNAME",     (0,0), (-1,0),  "Helvetica-Bold"),
                ("FONTSIZE",     (0,0), (-1,-1), 9),
                ("BACKGROUND",   (0,0), (-1,0),  colors.HexColor(BRAND)),
                ("TEXTCOLOR",    (0,0), (-1,0),  colors.white),
                ("ROWBACKGROUNDS",(0,1),(-1,-1),
                 [colors.HexColor("#f9fafb"), colors.HexColor("#f3f4f6")]),
                ("GRID",         (0,0), (-1,-1), 0.4, colors.HexColor("#e5e7eb")),
                ("PADDING",      (0,0), (-1,-1), 5),
                ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
            ]))
            return t

        hw   = d["hw"]
        cfg  = d["cfg"]
        base = d["base"]
        opt  = d["opt"]
        hus  = d["hus"]
        cr   = d["cr"]
        acc  = d.get("acc")

        story = []

        # Title
        story += [
            Paragraph("⚡ AeroEdge", title_s),
            Paragraph("Adaptive AI Deployment Optimizer — Analysis Report", sub_s),
            Paragraph(
                f"Generated: {datetime.datetime.now().strftime('%B %d, %Y  %H:%M')}  ·  "
                f"Model: {d['model_name']}",
                style("tiny", fontSize=8, textColor=colors.HexColor("#9ca3af"))),
            HRFlowable(width="100%", thickness=1.5,
                       color=colors.HexColor(BRAND), spaceAfter=12),
        ]

        # Hardware
        story.append(Paragraph("Hardware Profile", h2_s))
        story.append(tbl([
            ["Field", "Value"],
            ["Processor",       hw.cpu_name],
            ["Cores / Threads", f"{hw.cpu_physical_cores} physical  /  {hw.cpu_logical_threads} logical"],
            ["RAM",             f"{hw.ram_total_gb} GB total  /  {hw.ram_avail_gb} GB free"],
            ["AVX-512",         "✓" if hw.has_avx512 else "—"],
            ["AVX2",            "✓" if hw.has_avx2   else "—"],
            ["Ryzen AI NPU",    "✓" if hw.has_npu_hint else "—"],
            ["Thermal",         f"{hw.temp_c} °C" if hw.temp_c else "Unavailable"],
            ["Strategy",        cfg.strategy_label],
        ], widths=[60*mm, 110*mm]))
        story.append(Spacer(1, 8))

        # Latency
        story.append(Paragraph("Latency Benchmark", h2_s))
        story.append(Paragraph(
            f"{base.iters} iterations · 5 warm-up · batch=1 · CPUExecutionProvider", body_s))
        story.append(Spacer(1, 4))
        story.append(tbl([
            ["Metric",        "Baseline",             "Optimized"],
            ["Mean Latency",  f"{base.mean_ms} ms",   f"{opt.mean_ms} ms"],
            ["P50 Latency",   f"{base.p50_ms} ms",    f"{opt.p50_ms} ms"],
            ["P95 Latency",   f"{base.p95_ms} ms",    f"{opt.p95_ms} ms"],
            ["P99 Latency",   f"{base.p99_ms} ms",    f"{opt.p99_ms} ms"],
            ["Throughput",    f"{base.fps} FPS",       f"{opt.fps} FPS"],
            ["Memory (est.)", f"{base.mem_mb} MB",     f"{opt.mem_mb} MB"],
        ], widths=[55*mm, 62*mm, 53*mm]))
        story.append(Spacer(1, 8))

        # Throughput
        story.append(Paragraph("Production Throughput", h2_s))
        gain = round((d["tps_opt"] - d["tps_base"]) / max(d["tps_base"],1) * 100, 1)
        story.append(tbl([
            ["Config",    "Sessions", "Throughput",         "Gain"],
            ["Baseline",  "1",         f"{d['tps_base']} img/s", "—"],
            ["AeroEdge",  str(d["n_sessions"]), f"{d['tps_opt']} img/s",
             f"+{gain}%" if gain > 0 else f"{gain}%"],
        ], widths=[50*mm, 30*mm, 55*mm, 35*mm]))
        story.append(Spacer(1, 8))

        # Model compression
        if d.get("quant_applied"):
            story.append(Paragraph("Model Compression (INT8)", h2_s))
            drop = round((1 - d["opt_mb"]/d["base_mb"])*100, 1)
            story.append(tbl([
                ["Metric", "Value"],
                ["Original size",  f"{d['base_mb']} MB"],
                ["Quantized size", f"{d['opt_mb']} MB"],
                ["Size reduction", f"{drop}%"],
                ["Method",         "Dynamic INT8 (weights only)"],
            ], widths=[70*mm, 100*mm]))
            story.append(Spacer(1, 8))

        # Accuracy
        if acc and not acc.error:
            story.append(Paragraph("Accuracy Drift Validation", h2_s))
            story.append(tbl([
                ["Metric",          "Result",                        "Grade"],
                ["Cosine Similarity", f"{acc.cosine_sim_pct}%",
                 "✓ Pass" if acc.cosine_sim_pct >= 97 else "⚠ Review"],
                ["Top-1 Agreement",  f"{acc.top1_agree_pct}%",
                 "✓ Pass" if acc.top1_agree_pct >= 95 else "⚠ Review"],
                ["Max Deviation",    str(acc.max_deviation),          acc.grade],
            ], widths=[65*mm, 45*mm, 60*mm]))
            story.append(Spacer(1, 8))

        # HUS
        story.append(Paragraph("Hardware Utilization Score", h2_s))
        story.append(tbl([
            ["Config",    "Score",           "Notes"],
            ["Baseline",  f"{hus.before}%",  "Default ORT session"],
            ["AeroEdge",  f"{hus.after}%",   f"+{hus.unlocked}% unlocked"],
        ], widths=[50*mm, 40*mm, 80*mm]))
        story.append(Spacer(1, 8))

        # Cost
        story.append(Paragraph("Cost Intelligence", h2_s))
        story.append(tbl([
            ["Metric",            "Value"],
            ["Monthly — Cloud",   f"₹{cr.mo_cloud:,.0f}"],
            ["Monthly — Local",   f"₹{cr.mo_local:,.0f}"],
            ["Annual Savings",    f"₹{cr.annual:,.0f}"],
            ["Break-even",        f"{cr.breakeven_mo} months"],
        ], widths=[80*mm, 90*mm]))
        story.append(Spacer(1, 8))

        # Config
        story.append(Paragraph("Generated Deployment Config", h2_s))
        for line in d["config_code"].strip().split("\n"):
            story.append(Paragraph(
                (line or " ").replace(" ", "&nbsp;").replace("<","&lt;"),
                code_s))

        # Footer
        story += [
            Spacer(1, 12),
            HRFlowable(width="100%", thickness=0.5,
                       color=colors.HexColor("#e5e7eb"), spaceAfter=6),
            Paragraph(
                "⚡ AeroEdge — AMD Slingshot Hackathon  ·  "
                '"You already own the hardware. You\'re just not using it."',
                foot_s),
        ]

        doc.build(story)
        buf.seek(0)
        return buf
