"""Solution 4: Grounding Grid, Site Drainage & Stray-Current Corrosion AI Engine.

Capabilities:
- IEEE 80-inspired step-and-touch voltage safety margin estimator incorporating crushed-stone
  surface layer contamination (silt/weed degradation) and seasonal soil resistivity
- Stray-current interference & pipe-to-soil potential anomaly detector for buried water mains
- Dig-safe buried copper grounding-grid proximity guard for civil excavation/piling.
"""

from __future__ import annotations

import math
from pydantic import BaseModel, Field

from swb_ai_platform.llm_advisor import synthesize_summary
from swb_ai_platform.models import DisciplineActionPlan, SolutionReport, classify_risk


class ExcavationPoint(BaseModel):
    work_order_id: str
    x_ft: float
    y_ft: float
    depth_ft: float


class GroundingCorrosionInput(BaseModel):
    facility: str
    yard_id: str
    soil_resistivity_ohm_m: float = Field(45.0, gt=1.0)
    measured_grid_resistance_ohm: float = Field(0.8, gt=0.01)
    fault_current_ka: float = Field(18.0, gt=0.1)
    fault_clearing_time_s: float = Field(0.5, gt=0.05)
    gravel_depth_in: float = Field(6.0, ge=0.0)
    gravel_contamination_pct: float = Field(10.0, ge=0.0, le=100.0)  # silt/weeds lowering rho_s
    pipe_to_soil_potential_mv_cse: float = Field(-880.0)  # NACE criterion <= -850 mV CSE
    stray_current_shift_mv: float = Field(15.0, ge=0.0)
    drainage_ponding_detected: bool = False
    grid_bounds_ft: tuple[float, float, float, float] = (0.0, 0.0, 120.0, 80.0)  # xmin, ymin, xmax, ymax
    planned_excavations: list[ExcavationPoint] = Field(default_factory=list)


def analyze_grounding_corrosion(
    payload: GroundingCorrosionInput, enable_llm: bool = True
) -> SolutionReport:
    anomalies: list[str] = []
    ee_actions: list[str] = []
    civil_actions: list[str] = []
    mech_actions: list[str] = []

    # 1. IEEE 80-Inspired Crushed-Stone Surface Resistivity & Touch Voltage Limit (70 kg body)
    # Clean #57 washed granite ~3000 ohm-m; silt/weed contamination sharply drops rho_s
    clean_gravel_rho = 3000.0 if payload.gravel_depth_in >= 4.0 else 600.0
    effective_surface_rho = max(
        payload.soil_resistivity_ohm_m,
        clean_gravel_rho * math.exp(-0.032 * payload.gravel_contamination_pct),
    )
    cs_factor = 1.0 - (0.09 * (1.0 - payload.soil_resistivity_ohm_m / effective_surface_rho)) / (
        2.0 * max(payload.gravel_depth_in * 0.0254, 0.05) + 0.09
    )
    cs_factor = max(0.35, min(1.0, cs_factor))
    tolerable_touch_v = (1000.0 + 1.5 * cs_factor * effective_surface_rho) * (
        0.157 / math.sqrt(payload.fault_clearing_time_s)
    )

    # Approximate Ground Potential Rise (GPR) and mesh touch fraction (~28% of GPR)
    gpr_v = payload.fault_current_ka * 1000.0 * payload.measured_grid_resistance_ohm * 0.6  # split factor 0.6
    estimated_touch_v = gpr_v * 0.28
    touch_margin_pct = round(((tolerable_touch_v - estimated_touch_v) / max(tolerable_touch_v, 1.0)) * 100.0, 1)

    if touch_margin_pct < 10.0 or payload.measured_grid_resistance_ohm > 1.5:
        anomalies.append(
            f"Touch-voltage safety margin compromised ({touch_margin_pct:.1f}%): est. {estimated_touch_v:.0f} V "
            f"vs tolerable {tolerable_touch_v:.0f} V (grid R={payload.measured_grid_resistance_ohm} ohm)."
        )
        ee_actions.append(
            "Perform fall-of-potential ground test, verify relay fault-clearing speed, and install supplementary deep-driven ground rods."
        )
        civil_actions.append(
            f"Strip contaminated substation stone ({payload.gravel_contamination_pct:.0f}% silt/weeds), lay geotextile fabric, and install 6 in washed #57 granite."
        )

    if payload.drainage_ponding_detected:
        anomalies.append(f"Stormwater ponding detected in {payload.yard_id}, accelerating ground-rod corrosion and erosion.")
        civil_actions.append(
            "Regrade substation yard swales (min 1.5% slope) and clear perimeter French drains."
        )

    # 2. Stray-Current & Cathodic Protection Analysis on Adjacent Water/Sewer Mains
    cp_underprotected = payload.pipe_to_soil_potential_mv_cse > -850.0
    stray_interference = payload.stray_current_shift_mv >= 100.0
    if cp_underprotected or stray_interference:
        anomalies.append(
            f"Buried metallic pipe corrosion hazard: pipe-to-soil {payload.pipe_to_soil_potential_mv_cse:.0f} mV CSE "
            f"(target <= -850 mV), stray shift {payload.stray_current_shift_mv:.0f} mV."
        )
        mech_actions.append(
            "Inspect ductile-iron/steel water mains via ultrasonic wall-thickness UT scan; verify flange dielectric isolation kits."
        )
        ee_actions.append(
            "Adjust cathodic protection (CP) transformer-rectifier output and install drainage bond to mitigate stray DC/AC currents."
        )
        civil_actions.append(
            "Inspect soil backfill chemistry (chlorides/sulfates) and schedule sacrificial anode bed replacement."
        )

    # 3. Dig-Safe Buried Grounding Grid Proximity Check
    xmin, ymin, xmax, ymax = payload.grid_bounds_ft
    buffer_ft = 10.0
    dig_conflicts: list[str] = []
    for dig in payload.planned_excavations:
        in_zone = (xmin - buffer_ft <= dig.x_ft <= xmax + buffer_ft) and (
            ymin - buffer_ft <= dig.y_ft <= ymax + buffer_ft
        )
        if in_zone and dig.depth_ft >= 1.5:
            dig_conflicts.append(dig.work_order_id)
            anomalies.append(
                f"Excavation {dig.work_order_id} ({dig.x_ft}, {dig.y_ft}, depth {dig.depth_ft} ft) intersects buried copper grounding grid buffer."
            )
    if dig_conflicts:
        civil_actions.append(
            f"HOLD mechanical excavation on {', '.join(dig_conflicts)}; require GPR sweep and hand/vacuum daylighting of copper grid."
        )
        ee_actions.append(
            f"Issue energized-grounding permit and stand by with exothermic (Cadweld) splice kit for {', '.join(dig_conflicts)}."
        )

    # Risk Scoring
    risk_score = min(
        100.0,
        round(
            (38.0 if touch_margin_pct < 0 else (22.0 if touch_margin_pct < 10.0 else 5.0))
            + (22.0 if stray_interference else (12.0 if cp_underprotected else 0.0))
            + min(25.0, len(dig_conflicts) * 18.0)
            + (12.0 if payload.drainage_ponding_detected else 0.0),
            1,
        ),
    )
    risk_level = classify_risk(risk_score)

    disciplines = DisciplineActionPlan(
        ee=ee_actions or ["Maintain annual IEEE 81 ground-impedance testing and CP rectifier logs."],
        civil=civil_actions or ["Keep substation gravel weed-free and yard swales clear of sediment."],
        mechanical=mech_actions or ["Continue routine water-main test-station potential readings and valve vault inspections."],
    )
    metrics = {
        "yard_id": payload.yard_id,
        "effective_surface_rho_ohm_m": round(effective_surface_rho, 1),
        "tolerable_touch_v": round(tolerable_touch_v, 1),
        "estimated_touch_v": round(estimated_touch_v, 1),
        "touch_safety_margin_pct": touch_margin_pct,
        "cp_compliant": not cp_underprotected and not stray_interference,
        "dig_conflicts": dig_conflicts,
    }
    summary, llm_enriched = synthesize_summary(
        title="Grounding Grid, Site Drainage & Stray-Current Corrosion AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        anomalies=anomalies,
        disciplines=disciplines,
        metrics=metrics,
        enable_llm=enable_llm,
    )
    return SolutionReport(
        solution_id="04-grounding-corrosion-ai",
        title="Grounding Grid, Site Drainage & Stray-Current Corrosion AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        metrics=metrics,
        anomalies=anomalies,
        disciplines=disciplines,
        ai_summary=summary,
        llm_enriched=llm_enriched,
    )
