# services/cost_service.py
# Responsibility: cloud vs local cost comparison.
# To add AWS/GCP/Azure pricing APIs or currency conversion — add here only.

from __future__ import annotations
from dataclasses import dataclass
from config import COST_LIFE_MO


@dataclass
class CostResult:
    local_per_1m:  float
    cloud_per_1m:  float
    mo_local:      float
    mo_cloud:      float
    mo_saving:     float
    annual:        float
    breakeven_mo:  float | str
    assumptions:   dict


class CostService:
    """
    Transparent formula — every variable is auditable by judges:

        Cost per 1M predictions
          = (device_cost ÷ lifetime_predictions) × 1M    ← amortisation
          + (₹/kWh × TDP_kW × inference_hours_per_1M)   ← electricity

    All inputs are shown in the UI. No hidden parameters.
    """

    @staticmethod
    def compute(mean_ms:     float,
                tdp_watts:   float,
                elec_per_kwh:float,
                device_cost: float,
                cloud_per_1m:float,
                mo_preds:    int,
                life_months: int = COST_LIFE_MO) -> CostResult:

        # Electricity cost per 1M inferences
        hours_per_1m = (mean_ms / 1000) * 1_000_000 / 3600
        elec_cost    = elec_per_kwh * (tdp_watts / 1000) * hours_per_1m

        # Device amortisation per 1M inferences
        lifetime_preds = mo_preds * life_months
        amort_per_1m   = (device_cost / lifetime_preds) * 1_000_000 if lifetime_preds > 0 else 0

        local_1m = round(elec_cost + amort_per_1m, 2)
        mo_local = round(local_1m * mo_preds / 1_000_000, 2)
        mo_cloud = round(cloud_per_1m * mo_preds / 1_000_000, 2)
        mo_save  = round(mo_cloud - mo_local, 2)
        annual   = round(mo_save * 12, 2)
        beven    = round(device_cost / mo_save, 1) if mo_save > 0 else "N/A"

        return CostResult(
            local_per_1m  = local_1m,
            cloud_per_1m  = cloud_per_1m,
            mo_local      = mo_local,
            mo_cloud      = mo_cloud,
            mo_saving     = mo_save,
            annual        = annual,
            breakeven_mo  = beven,
            assumptions={
                "TDP (watts)":            tdp_watts,
                "Electricity (₹/kWh)":   elec_per_kwh,
                "Device cost (₹)":       device_cost,
                "Device life (months)":  life_months,
                "Monthly predictions":   mo_preds,
                "Cloud rate per 1M (₹)": cloud_per_1m,
            },
        )
