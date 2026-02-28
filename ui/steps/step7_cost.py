# ui/steps/step7_cost.py
# Renders Step 7: cost intelligence report.
# Calls:  CostService.compute()

import streamlit as st
import pandas as pd
from services import CostService, CostResult
from ui.components import section_header, metric_card


def render(mean_ms: float, tdp: float, elec: float,
           dev_cost: float, cloud_1m: float, mo_preds: int) -> CostResult:
    section_header("💰 Step 7 — Cost Intelligence Report")

    cr = CostService.compute(
        mean_ms=mean_ms, tdp_watts=tdp, elec_per_kwh=elec,
        device_cost=dev_cost, cloud_per_1m=cloud_1m, mo_preds=mo_preds,
    )

    c1, c2, c3 = st.columns(3)
    with c1: metric_card("Monthly — Cloud API",  f"₹{cr.mo_cloud:,.0f}", "API equivalent")
    with c2: metric_card("Monthly — Local",       f"₹{cr.mo_local:,.0f}", "AeroEdge config")
    with c3: metric_card("Annual Savings",        f"₹{cr.annual:,.0f}",
                         f"Break-even: {cr.breakeven_mo} months")

    st.markdown(f"""
    <div style="background:#0a1a0a;border:1px solid #14532d;border-radius:12px;
                padding:1.2rem 1.5rem;margin:0.8rem 0;
                display:flex;align-items:center;justify-content:space-between;">
      <div>
        <div style="color:#4ade80;font-size:1.15rem;font-weight:700;">
          Running locally saves ₹{cr.annual:,.0f} annually
        </div>
        <div style="color:#6b7280;font-size:0.85rem;margin-top:2px;">
          vs cloud API · break-even on device: {cr.breakeven_mo} months
        </div>
      </div>
      <div style="font-size:2rem;">💰</div>
    </div>""", unsafe_allow_html=True)

    with st.expander("📋 Transparent formula + all assumptions (auditable)"):
        st.markdown("""
**Formula — every variable is explicit:**
```
Cost per 1M predictions
  = (device_cost ÷ lifetime_predictions) × 1M    ← amortisation
  + (₹/kWh × TDP_kW × inference_hours_per_1M)   ← electricity
```
No hidden parameters. Adjust sliders to model your scenario.""")
        df = pd.DataFrame(
            list(cr.assumptions.items()),
            columns=["Assumption", "Value"]
        )
        st.dataframe(df, hide_index=True, use_container_width=True)

    return cr
