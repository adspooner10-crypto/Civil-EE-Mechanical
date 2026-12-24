"""Solution 3: Pump Station Process-Interface, H2S Corrosion & Seal Integrity AI Engine.

Capabilities:
- Biogenic sulfuric acid (H2S) corrosion rate & structural Remaining Useful Life (RUL) model
- Class I Div 1/2 wet-well / dry-well hazardous boundary seal breach classifier
- Coupled Civil-Mechanical-Electrical root-cause classifier separating foundation tilt/grout
  degradation from shaft misalignment and VFD harmonic current imbalance.
"""

from __future__ import annotations

import math
from pydantic import BaseModel, Field

from swb_ai_platform.llm_advisor import synthesize_summary
from swb_ai_platform.models import DisciplineActionPlan, SolutionReport, classify_risk


class PumpInterfaceInput(BaseModel):
    facility: str
    pump_unit_id: str
    wet_well_h2s_ppm: float = Field(15.0, ge=0.0)
    dry_room_h2s_ppm: float = Field(0.0, ge=0.0)
    ambient_temp_c: float = Field(28.0)
    concrete_cover_remaining_mm: float = Field(38.0, ge=0.0)
    wall_seal_moisture_detected: bool = False
    motor_vibration_mm_s: float = Field(2.1, ge=0.0)
    foundation_tilt_mm_per_m: float = Field(0.1, ge=0.0)
    anchor_bolt_torque_loss_pct: float = Field(3.0, ge=0.0, le=100.0)
    vfd_current_imbalance_pct: float = Field(1.2, ge=0.0, le=100.0)
    vfd_thd_pct: float = Field(4.0, ge=0.0, le=100.0)
    gantry_crane_certified: bool = True


def analyze_pump_interface(payload: PumpInterfaceInput, enable_llm: bool = True) -> SolutionReport:
    anomalies: list[str] = []
    ee_actions: list[str] = []
    civil_actions: list[str] = []
    mech_actions: list[str] = []

    # 1. Biogenic H2S Concrete & Hanger Corrosion Rate Model (mm/year)
    temp_accel = math.exp(0.045 * (payload.ambient_temp_c - 20.0))
    corrosion_rate_mm_yr = round(0.15 * (payload.wet_well_h2s_ppm ** 0.65) * temp_accel, 2)
    rul_years = round(payload.concrete_cover_remaining_mm / max(corrosion_rate_mm_yr, 0.05), 1)

    if corrosion_rate_mm_yr >= 2.5 or rul_years <= 8.0:
        anomalies.append(
            f"Aggressive H2S corrosion ({payload.wet_well_h2s_ppm} ppm -> {corrosion_rate_mm_yr} mm/yr; "
            f"concrete rebar cover RUL ~{rul_years} yrs)."
        )
        civil_actions.append(
            "Schedule calcium-aluminate mortar lining / epoxy coating in wet well and swap galvanized cable-tray hangers to FRP or 316L stainless."
        )
        mech_actions.append(
            "Increase wet-well odor-control scrubber air changes per hour (ACH) and verify foul-air damper seals."
        )

    # 2. Class I Div 1/2 Hazardous Boundary Seal Integrity
    boundary_breach = payload.dry_room_h2s_ppm >= 1.0 or payload.wall_seal_moisture_detected
    if boundary_breach:
        anomalies.append(
            f"Wet-well / dry-well boundary breach detected (dry-room H2S={payload.dry_room_h2s_ppm} ppm, "
            f"link-seal moisture={payload.wall_seal_moisture_detected})."
        )
        ee_actions.append(
            "Enforce Class I Div 1/2 interlock; inspect NEC 501.15 conduit explosion-proof seal-off fittings (EYS) and verify gas detectors."
        )
        civil_actions.append(
            "Replace leaking modular wall-penetration link-seals and re-grout concrete sleeve annulus with non-shrink waterproof grout."
        )
        mech_actions.append(
            "Verify positive supply air pressurization (+0.1 in WC) in dry electrical/MCC room relative to wet well."
        )

    # 3. Coupled Root-Cause Classifier (Civil Foundation vs. Mechanical Shaft vs. EE VFD)
    root_causes: list[str] = []
    if payload.motor_vibration_mm_s >= 4.5:
        if payload.foundation_tilt_mm_per_m >= 0.5 or payload.anchor_bolt_torque_loss_pct >= 15.0:
            root_causes.append("civil_foundation_or_grout")
            anomalies.append(
                f"High motor vibration ({payload.motor_vibration_mm_s} mm/s) correlated with foundation tilt "
                f"({payload.foundation_tilt_mm_per_m} mm/m) and {payload.anchor_bolt_torque_loss_pct}% anchor-bolt torque loss."
            )
            civil_actions.append(
                "Regrout pump-motor soleplate with high-strength non-shrink epoxy grout and re-tension/replace anchor bolts."
            )
            mech_actions.append(
                "Perform laser shaft re-alignment after civil soleplate regrouting; inspect lower guide bearings."
            )
        else:
            root_causes.append("mechanical_alignment_or_bearing")
            anomalies.append(
                f"Elevated mechanical vibration ({payload.motor_vibration_mm_s} mm/s) with stable foundation -> bearing wear or shaft misalignment."
            )
            mech_actions.append(
                "Schedule laser alignment, impeller balance check, and bearing replacement."
            )

    if payload.vfd_current_imbalance_pct >= 3.0 or payload.vfd_thd_pct >= 8.0:
        root_causes.append("electrical_vfd_power_quality")
        anomalies.append(
            f"VFD electrical anomaly (current imbalance {payload.vfd_current_imbalance_pct}%, THD {payload.vfd_thd_pct}%)."
        )
        ee_actions.append(
            "Inspect VFD IGBT output stage, check motor winding insulation resistance (Megger), and tune active harmonic filter."
        )

    if not payload.gantry_crane_certified:
        anomalies.append("Overhead motor-pull gantry crane certification lapsed; heavy motor removal blocked.")
        civil_actions.append("Inspect crane runway beams, corbels, and rail anchorages for corrosion.")
        mech_actions.append("Complete OSHA 1910.179 load test and hoist brake recertification prior to pump pull.")

    # Risk Scoring
    risk_score = min(
        100.0,
        round(
            (35.0 if boundary_breach else 0.0)
            + min(25.0, corrosion_rate_mm_yr * 6.0)
            + min(25.0, max(0.0, payload.motor_vibration_mm_s - 2.0) * 5.0)
            + (12.0 if payload.vfd_current_imbalance_pct >= 3.0 or payload.vfd_thd_pct >= 8.0 else 0.0)
            + (10.0 if not payload.gantry_crane_certified else 0.0),
            1,
        ),
    )
    risk_level = classify_risk(risk_score)

    disciplines = DisciplineActionPlan(
        ee=ee_actions or ["Maintain VFD harmonic logging and quarterly hazardous-area seal inspections."],
        civil=civil_actions or ["Track wet-well concrete cover thickness and anchor bolt torque annually."],
        mechanical=mech_actions or ["Continue monthly pump vibration trending and odor-control scrubber balancing."],
    )
    metrics = {
        "pump_unit_id": payload.pump_unit_id,
        "h2s_corrosion_rate_mm_per_yr": corrosion_rate_mm_yr,
        "concrete_cover_rul_years": rul_years,
        "hazardous_boundary_breach": boundary_breach,
        "diagnosed_root_causes": root_causes or ["nominal"],
    }
    summary, llm_enriched = synthesize_summary(
        title="Pump Station Process-Interface, H2S Corrosion & Seal AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        anomalies=anomalies,
        disciplines=disciplines,
        metrics=metrics,
        enable_llm=enable_llm,
    )
    return SolutionReport(
        solution_id="03-pump-interface-ai",
        title="Pump Station Process-Interface, H2S Corrosion & Seal AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        metrics=metrics,
        anomalies=anomalies,
        disciplines=disciplines,
        ai_summary=summary,
        llm_enriched=llm_enriched,
    )
