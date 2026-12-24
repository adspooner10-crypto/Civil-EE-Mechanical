"""Solution 1: Underground Duct Bank, Cable Trench & Electrical Vault AI Engine.

Capabilities:
- 3D subsurface clearance & utility clash detection against sewer/water/gas/legacy lines
- Neher-McGrath-inspired soil thermal resistivity ampacity derating prediction
- Logistic fault-probability model combining vault water level, sump pump duty cycles,
  differential soil settlement, and medium/high-voltage splice age.
"""

from __future__ import annotations

import math
from pydantic import BaseModel, Field

from swb_ai_platform.llm_advisor import synthesize_summary
from swb_ai_platform.models import DisciplineActionPlan, SolutionReport, classify_risk


class BuriedUtility(BaseModel):
    utility_id: str
    utility_type: str  # e.g., "sewer_force_main", "water_main", "gas", "chemical", "legacy_25hz_cable"
    x_ft: float
    y_ft: float
    depth_ft: float
    diameter_in: float = 12.0


class DuctBankInput(BaseModel):
    facility: str
    vault_id: str
    duct_x_ft: float
    duct_y_ft: float
    duct_depth_ft: float
    voltage_kv: float = Field(13.8, gt=0)
    nominal_ampacity_a: float = Field(450.0, gt=0)
    soil_thermal_resistivity_c_cm_w: float = Field(90.0, gt=20.0)
    duct_fill_ratio: float = Field(0.40, ge=0.0, le=1.0)
    vault_water_depth_in: float = Field(0.0, ge=0.0)
    vault_height_in: float = Field(96.0, gt=12.0)
    sump_cycles_per_day: int = Field(2, ge=0)
    sump_run_minutes_per_cycle: float = Field(4.0, ge=0.0)
    differential_settlement_in: float = Field(0.0, ge=0.0)
    splice_age_years: float = Field(10.0, ge=0.0)
    nearby_utilities: list[BuriedUtility] = Field(default_factory=list)


# Minimum horizontal/3D clearances (ft) per utility class
MIN_CLEARANCE_FT = {
    "gas": 3.0,
    "chemical": 3.5,
    "sewer_force_main": 2.5,
    "water_main": 2.0,
    "legacy_25hz_cable": 1.5,
}


def analyze_duct_bank(payload: DuctBankInput, enable_llm: bool = True) -> SolutionReport:
    anomalies: list[str] = []
    ee_actions: list[str] = []
    civil_actions: list[str] = []
    mech_actions: list[str] = []

    # 1. 3D Spatial Clash Detection
    clashes: list[dict[str, float | str]] = []
    for util in payload.nearby_utilities:
        center_dist = math.sqrt(
            (payload.duct_x_ft - util.x_ft) ** 2
            + (payload.duct_y_ft - util.y_ft) ** 2
            + (payload.duct_depth_ft - util.depth_ft) ** 2
        )
        edge_clearance = max(0.0, center_dist - (util.diameter_in / 24.0))
        req = MIN_CLEARANCE_FT.get(util.utility_type, 2.0)
        if edge_clearance < req:
            clashes.append(
                {
                    "utility_id": util.utility_id,
                    "utility_type": util.utility_type,
                    "clearance_ft": round(edge_clearance, 2),
                    "required_ft": req,
                }
            )
            anomalies.append(
                f"Subsurface clearance violation with {util.utility_type} ({util.utility_id}): "
                f"{edge_clearance:.2f} ft < {req:.1f} ft required."
            )

    # 2. Neher-McGrath-inspired Thermal Resistivity & Fill Ampacity Derating
    # Reference soil rho = 90 C-cm/W; higher rho restricts heat dissipation
    rho_factor = math.sqrt(90.0 / max(payload.soil_thermal_resistivity_c_cm_w, 40.0))
    fill_penalty = 1.0 - max(0.0, (payload.duct_fill_ratio - 0.40) * 0.65)
    derating_factor = min(1.05, max(0.45, rho_factor * fill_penalty))
    effective_ampacity = round(payload.nominal_ampacity_a * derating_factor, 1)

    if derating_factor < 0.88:
        anomalies.append(
            f"Thermal ampacity derating severe ({derating_factor:.2f}x -> {effective_ampacity} A) "
            f"due to soil resistivity {payload.soil_thermal_resistivity_c_cm_w} C-cm/W and {payload.duct_fill_ratio*100:.0f}% fill."
        )
        ee_actions.append(
            f"Derate {payload.voltage_kv} kV feeder to {effective_ampacity} A or shift load to parallel duct bank."
        )
        civil_actions.append(
            "Replace native backfill with fluidized thermal backfill (FTB, rho <= 60 C-cm/W) and verify red-concrete encasement."
        )

    # 3. Logistic Fault Probability Model (Infiltration + Settlement + Splice Age)
    water_ratio = min(1.0, payload.vault_water_depth_in / payload.vault_height_in)
    z = (
        -3.2
        + 4.5 * water_ratio
        + 1.35 * payload.differential_settlement_in
        + 0.06 * payload.splice_age_years
        + (0.9 if payload.sump_cycles_per_day > 20 else 0.0)
    )
    fault_prob = 1.0 / (1.0 + math.exp(-z))

    if payload.vault_water_depth_in >= 12.0:
        anomalies.append(
            f"Vault {payload.vault_id} infiltration critical: {payload.vault_water_depth_in:.1f} in standing water."
        )
        ee_actions.append(
            f"Inspect submerged {payload.voltage_kv} kV splices in {payload.vault_id} for partial discharge and water-treeing."
        )
        civil_actions.append(
            f"Inject hydrophilic polyurethane grout into {payload.vault_id} wall joints and reseal conduit duct bells."
        )

    if payload.differential_settlement_in >= 1.0:
        anomalies.append(
            f"Differential settlement of {payload.differential_settlement_in:.2f} in threatens conduit shear at vault wall."
        )
        civil_actions.append(
            "Install flexible expansion/deflection couplings and underpin duct bank with helical piers or geofoam relief."
        )

    # 4. Mechanical Sump & Ventilation Telemetry
    sump_duty_hours = (payload.sump_cycles_per_day * payload.sump_run_minutes_per_cycle) / 60.0
    if payload.sump_cycles_per_day >= 18 or sump_duty_hours >= 4.0:
        anomalies.append(
            f"Sump pump short-cycling / high duty ({payload.sump_cycles_per_day} cycles/day, {sump_duty_hours:.1f} hr/day)."
        )
        mech_actions.append(
            f"Inspect {payload.vault_id} sump discharge check valve (suspected backflow) and install duplex lead/lag float switches."
        )
    if payload.vault_water_depth_in >= 6.0 or derating_factor < 0.90:
        mech_actions.append(
            f"Deploy portable forced-air dehumidification/cooling blower prior to confined-space entry into {payload.vault_id}."
        )

    if clashes:
        civil_actions.append(
            "Perform vacuum hydro-excavation (potholing) and update GIS/BIM as-built elevations before trenching."
        )
        ee_actions.append(
            "Verify magnetic shielding / thermal barrier separation where high-voltage ducts cross legacy utilities."
        )
        mech_actions.append(
            "Coordinate pipe thrust-block and isolation valve clearances on adjacent water/sewer force mains during excavation."
        )

    # Aggregate Risk Score (0-100)
    risk_score = min(
        100.0,
        round(
            fault_prob * 55.0
            + min(25.0, len(clashes) * 14.0)
            + max(0.0, (0.95 - derating_factor) * 60.0),
            1,
        ),
    )
    risk_level = classify_risk(risk_score)

    disciplines = DisciplineActionPlan(
        ee=ee_actions or ["Maintain standard infrared thermography and feeder load monitoring."],
        civil=civil_actions or ["Log vault elevation benchmark and maintain red-concrete duct bank marker tape."],
        mechanical=mech_actions or ["Keep quarterly sump pump test and check-valve exercising schedule."],
    )
    metrics = {
        "vault_id": payload.vault_id,
        "clash_count": len(clashes),
        "clashes": clashes,
        "ampacity_derating_factor": round(derating_factor, 3),
        "effective_ampacity_a": effective_ampacity,
        "splice_fault_probability_pct": round(fault_prob * 100.0, 1),
        "sump_duty_hours_per_day": round(sump_duty_hours, 2),
    }
    summary, llm_enriched = synthesize_summary(
        title="Underground Duct Bank, Cable Trench & Vault Intelligence",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        anomalies=anomalies,
        disciplines=disciplines,
        metrics=metrics,
        enable_llm=enable_llm,
    )
    return SolutionReport(
        solution_id="01-duct-bank-vault-ai",
        title="Underground Duct Bank, Cable Trench & Vault Intelligence",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        metrics=metrics,
        anomalies=anomalies,
        disciplines=disciplines,
        ai_summary=summary,
        llm_enriched=llm_enriched,
    )
