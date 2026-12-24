"""Solution 2: Substation, Switchgear & Flood/Containment Envelope AI Engine.

Capabilities:
- Flood resilience & time-to-inundation prediction vs. Base Flood Elevation (BFE) + freeboard
- EPA SPCC transformer secondary oil-containment volumetric compliance (110% oil + 25-yr storm)
- NEC 110.26 working-clearance & structural pad spalling risk evaluation
- Mechanical oil-water separator & electrical-room HVAC/floodgate readiness diagnostics.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from swb_ai_platform.llm_advisor import synthesize_summary
from swb_ai_platform.models import DisciplineActionPlan, SolutionReport, classify_risk


class SubstationEnvelopeInput(BaseModel):
    facility: str
    substation_id: str
    switchgear_floor_elev_ft: float
    base_flood_elev_ft: float
    forecast_surge_elev_ft: float
    floodgate_seal_health_pct: float = Field(95.0, ge=0.0, le=100.0)
    largest_transformer_oil_gal: float = Field(2500.0, gt=0.0)
    containment_basin_area_sqft: float = Field(450.0, gt=10.0)
    containment_wall_height_ft: float = Field(2.0, gt=0.1)
    design_25yr_24hr_rain_in: float = Field(9.5, ge=0.0)
    oil_water_separator_turbidity_ntu: float = Field(8.0, ge=0.0)
    pad_crack_width_mm: float = Field(0.2, ge=0.0)
    pad_spalling_area_pct: float = Field(1.0, ge=0.0, le=100.0)
    nec_working_clearance_in: float = Field(48.0, ge=0.0)
    system_voltage_v: int = Field(4160, gt=0)
    room_relative_humidity_pct: float = Field(52.0, ge=0.0, le=100.0)


def analyze_substation_envelope(
    payload: SubstationEnvelopeInput, enable_llm: bool = True
) -> SolutionReport:
    anomalies: list[str] = []
    ee_actions: list[str] = []
    civil_actions: list[str] = []
    mech_actions: list[str] = []

    # 1. Flood Elevation & Freeboard Analysis (ASCE 24 critical facility target: BFE + 2.0 ft)
    target_elev = payload.base_flood_elev_ft + 2.0
    freeboard_gap_ft = round(target_elev - payload.switchgear_floor_elev_ft, 2)
    surge_margin_ft = round(payload.switchgear_floor_elev_ft - payload.forecast_surge_elev_ft, 2)

    if surge_margin_ft <= 0.5:
        anomalies.append(
            f"Switchgear floor ({payload.switchgear_floor_elev_ft} ft) has only {surge_margin_ft} ft margin "
            f"above forecast surge ({payload.forecast_surge_elev_ft} ft)."
        )
        ee_actions.append(
            "Stage pre-storm controlled de-energization protocol and transfer critical pump feeders to elevated backup bus."
        )
        civil_actions.append(
            f"Deploy temporary flood logs immediately; plan permanent switchgear elevation retrofit (+{max(2.0, freeboard_gap_ft):.1f} ft)."
        )
    elif freeboard_gap_ft > 0:
        anomalies.append(
            f"Substation {payload.substation_id} is {freeboard_gap_ft} ft below ASCE 24 critical facility elevation (BFE + 2 ft)."
        )
        civil_actions.append(
            f"Add {freeboard_gap_ft:.1f} ft concrete floodwall/curb with watertight bus-duct and conduit bulkhead seals."
        )

    # 2. EPA SPCC Oil Containment Capacity Check (110% oil volume + 25-yr 24-hr rainfall)
    basin_capacity_gal = payload.containment_basin_area_sqft * payload.containment_wall_height_ft * 7.48052
    rain_volume_gal = payload.containment_basin_area_sqft * (payload.design_25yr_24hr_rain_in / 12.0) * 7.48052
    required_spcc_gal = payload.largest_transformer_oil_gal * 1.10 + rain_volume_gal
    spcc_deficit_gal = round(max(0.0, required_spcc_gal - basin_capacity_gal), 1)
    spcc_compliant = spcc_deficit_gal == 0.0

    if not spcc_compliant:
        anomalies.append(
            f"EPA SPCC containment deficit: {spcc_deficit_gal:.0f} gal short "
            f"(capacity {basin_capacity_gal:.0f} gal vs required {required_spcc_gal:.0f} gal incl. storm freeboard)."
        )
        civil_actions.append(
            f"Raise transformer containment dike or add remote oil holding vault to recover {spcc_deficit_gal:.0f} gal capacity."
        )

    # 3. NEC 110.26 / 110.34 Working Clearance Compliance
    req_clearance_in = 48.0 if payload.system_voltage_v > 1000 else 36.0
    if payload.nec_working_clearance_in < req_clearance_in:
        anomalies.append(
            f"NEC working clearance violation: {payload.nec_working_clearance_in:.1f} in < {req_clearance_in:.0f} in "
            f"required for {payload.system_voltage_v} V switchgear."
        )
        ee_actions.append(
            "Flag arc-flash egress hazard; re-layout MCC lineup or require remote racking operators until clearance is restored."
        )
        civil_actions.append(
            "Reconfigure interior partition/structural column clearance or extend switchgear room footprint."
        )

    # 4. Concrete Equipment Pad Condition
    if payload.pad_crack_width_mm >= 1.5 or payload.pad_spalling_area_pct >= 8.0:
        anomalies.append(
            f"Transformer/switchgear pad degradation (crack {payload.pad_crack_width_mm} mm, spalling {payload.pad_spalling_area_pct}%)."
        )
        civil_actions.append(
            "Chip loose concrete, treat corroded rebar with zinc-rich primer, and restore pad with structural epoxy mortar."
        )
        ee_actions.append(
            "Check transformer bushing stress and grounding strap continuity for differential pad movement."
        )

    # 5. Mechanical Envelope Subsystems (Oil-Water Separator, Floodgates, Dehumidification)
    if payload.oil_water_separator_turbidity_ntu > 25.0:
        anomalies.append(
            f"Oil-water separator discharge turbidity elevated ({payload.oil_water_separator_turbidity_ntu} NTU > 25 NTU limit)."
        )
        mech_actions.append(
            "Clean coalescing plates, replace oil-stop float valve, and flush sludge weir in transformer separator."
        )
    if payload.floodgate_seal_health_pct < 80.0:
        anomalies.append(
            f"Floodgate EPDM compression seal degraded ({payload.floodgate_seal_health_pct:.0f}% health)."
        )
        mech_actions.append(
            "Replace floodgate gaskets and pressure-test hydraulic/manual dogging actuators before storm season."
        )
    if payload.room_relative_humidity_pct >= 65.0:
        anomalies.append(
            f"Switchgear room humidity high ({payload.room_relative_humidity_pct:.0f}% RH), risking busbar tracking/condensation."
        )
        mech_actions.append(
            "Service electrical-room desiccant dehumidifier/HVAC reheat coil and verify positive room pressurization."
        )
        ee_actions.append(
            "Verify switchgear space heaters and thermostatic controls are energized on all cubicles."
        )

    # Risk Scoring
    flood_risk = 40.0 if surge_margin_ft <= 0.5 else (20.0 if freeboard_gap_ft > 0 else 5.0)
    spcc_risk = 20.0 if not spcc_compliant else 0.0
    pad_risk = min(20.0, payload.pad_crack_width_mm * 5.0 + payload.pad_spalling_area_pct * 0.8)
    clearance_risk = 15.0 if payload.nec_working_clearance_in < req_clearance_in else 0.0
    mech_risk = (
        (10.0 if payload.oil_water_separator_turbidity_ntu > 25.0 else 0.0)
        + (10.0 if payload.floodgate_seal_health_pct < 80.0 else 0.0)
        + (8.0 if payload.room_relative_humidity_pct >= 65.0 else 0.0)
    )
    risk_score = min(100.0, round(flood_risk + spcc_risk + pad_risk + clearance_risk + mech_risk, 1))
    risk_level = classify_risk(risk_score)

    disciplines = DisciplineActionPlan(
        ee=ee_actions or ["Continue routine thermography and switchgear space-heater verification."],
        civil=civil_actions or ["Maintain annual concrete pad inspection and floodwall joint sealing."],
        mechanical=mech_actions or ["Continue quarterly floodgate actuation test and HVAC filter replacement."],
    )
    metrics = {
        "substation_id": payload.substation_id,
        "surge_margin_ft": surge_margin_ft,
        "asce24_freeboard_gap_ft": max(0.0, freeboard_gap_ft),
        "spcc_compliant": spcc_compliant,
        "spcc_basin_capacity_gal": round(basin_capacity_gal, 1),
        "spcc_required_gal": round(required_spcc_gal, 1),
        "spcc_deficit_gal": spcc_deficit_gal,
        "nec_clearance_compliant": payload.nec_working_clearance_in >= req_clearance_in,
    }
    summary, llm_enriched = synthesize_summary(
        title="Substation, Switchgear & Flood/Containment Envelope AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        anomalies=anomalies,
        disciplines=disciplines,
        metrics=metrics,
        enable_llm=enable_llm,
    )
    return SolutionReport(
        solution_id="02-substation-envelope-ai",
        title="Substation, Switchgear & Flood/Containment Envelope AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        metrics=metrics,
        anomalies=anomalies,
        disciplines=disciplines,
        ai_summary=summary,
        llm_enriched=llm_enriched,
    )
