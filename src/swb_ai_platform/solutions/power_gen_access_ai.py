"""Solution 5: Captive Power Generation, Backup Power & Heavy-Access AI Engine.

Capabilities:
- Aging turbine/generator dynamic foundation fatigue & harmonic shift monitor (25 Hz / 60 Hz)
- Heavy-haul access road soil-bearing & overhead energized-line clearance verifier for
  emergency mobile transformers and cranes
- Constraint-based N-1 outage sequencer checking storm probability, reserve margin, and
  cooling-water intake differential head before approving maintenance windows.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from swb_ai_platform.llm_advisor import synthesize_summary
from swb_ai_platform.models import DisciplineActionPlan, SolutionReport, classify_risk


class PowerGenAccessInput(BaseModel):
    facility: str
    power_plant_id: str
    online_generation_mw: float = Field(45.0, ge=0.0)
    peak_pumping_demand_mw: float = Field(34.0, gt=0.0)
    largest_unit_mw: float = Field(15.0, gt=0.0)
    legacy_25hz_dependency_pct: float = Field(20.0, ge=0.0, le=100.0)
    storm_probability_72hr_pct: float = Field(15.0, ge=0.0, le=100.0)
    turbine_foundation_vib_mm_s: float = Field(2.4, ge=0.0)
    foundation_natural_freq_shift_pct: float = Field(1.0, ge=0.0)
    cooling_intake_diff_head_ft: float = Field(0.8, ge=0.0)
    fuel_dike_crack_detected: bool = False
    mobile_transformer_gross_tons: float = Field(85.0, gt=0.0)
    access_road_bearing_capacity_tons: float = Field(100.0, gt=0.0)
    soil_saturation_pct: float = Field(40.0, ge=0.0, le=100.0)
    overhead_line_clearance_ft: float = Field(24.0, ge=0.0)
    overhead_line_kv: float = Field(115.0, gt=0.0)


def analyze_power_gen_access(
    payload: PowerGenAccessInput, enable_llm: bool = True
) -> SolutionReport:
    anomalies: list[str] = []
    ee_actions: list[str] = []
    civil_actions: list[str] = []
    mech_actions: list[str] = []

    # 1. N-1 Reserve Margin & Outage Sequencing Gate
    n_minus_1_mw = round(payload.online_generation_mw - payload.largest_unit_mw, 2)
    reserve_deficit_mw = round(max(0.0, payload.peak_pumping_demand_mw - n_minus_1_mw), 2)
    outage_approved = (reserve_deficit_mw == 0.0) and (payload.storm_probability_72hr_pct < 35.0)

    if reserve_deficit_mw > 0:
        anomalies.append(
            f"N-1 generation shortfall: losing largest unit ({payload.largest_unit_mw} MW) leaves "
            f"{n_minus_1_mw} MW vs {payload.peak_pumping_demand_mw} MW peak pumping demand (deficit {reserve_deficit_mw} MW)."
        )
        ee_actions.append(
            "Defer planned generator/switchgear outages; pre-stage mobile diesel generators and verify utility tie-breaker auto-transfer."
        )
    if payload.storm_probability_72hr_pct >= 35.0:
        anomalies.append(
            f"72-hr severe storm probability ({payload.storm_probability_72hr_pct:.0f}%) triggers outage freeze."
        )
        ee_actions.append(
            "Lock all 25 Hz / 60 Hz frequency changers and drainage feeders in storm-ready normal configuration."
        )
    if payload.legacy_25hz_dependency_pct >= 25.0:
        ee_actions.append(
            f"Prioritize 25 Hz-to-60 Hz feeder migration ({payload.legacy_25hz_dependency_pct:.0f}% legacy load remaining)."
        )

    # 2. Aging Turbine Hall Foundation Fatigue & Vibration
    if payload.turbine_foundation_vib_mm_s >= 4.0 or payload.foundation_natural_freq_shift_pct >= 5.0:
        anomalies.append(
            f"Turbine foundation structural fatigue signature (vib {payload.turbine_foundation_vib_mm_s} mm/s, "
            f"natural frequency shift {payload.foundation_natural_freq_shift_pct:.1f}%)."
        )
        civil_actions.append(
            "Perform modal impact hammer testing and ultrasonic pulse-velocity scan on turbine pedestal concrete; check pile cap integrity."
        )
        mech_actions.append(
            "Inspect turbine rotor balance, bearing oil film temperature, and flexible expansion joints."
        )

    # 3. Cooling-Water Intake & Fuel Containment Checks
    if payload.cooling_intake_diff_head_ft >= 2.0:
        anomalies.append(
            f"Cooling-water intake blockage: differential head {payload.cooling_intake_diff_head_ft:.1f} ft (>= 2.0 ft alarm)."
        )
        mech_actions.append(
            "Backwash traveling intake screens, clear trash racks, and check condenser cooling pump NPSH."
        )
        civil_actions.append(
            "Inspect intake culvert wingwalls and schedule sediment dredging at river/canal intake structure."
        )

    if payload.fuel_dike_crack_detected:
        anomalies.append("Secondary fuel-tank containment dike crack detected (EPA SPCC environmental risk).")
        civil_actions.append(
            "Seal containment dike expansion joints with fuel-resistant polysulfide elastomer and pressure-test drain valves."
        )
        mech_actions.append(
            "Verify diesel day-tank overfill alarms and interstitial leak sensors on fuel transfer piping."
        )

    # 4. Heavy-Haul Mobilization & OSHA 1926.1408 Overhead Line Clearance
    # Saturated subgrade reduces effective road bearing capacity
    effective_road_tons = round(
        payload.access_road_bearing_capacity_tons * (1.0 - max(0.0, (payload.soil_saturation_pct - 50.0) * 0.008)),
        1,
    )
    heavy_haul_ok = effective_road_tons >= payload.mobile_transformer_gross_tons
    # OSHA minimum approach distance for cranes + boom envelope margin (ft)
    req_overhead_ft = 20.0 if payload.overhead_line_kv <= 350 else 25.0
    overhead_ok = payload.overhead_line_clearance_ft >= req_overhead_ft

    if not heavy_haul_ok:
        anomalies.append(
            f"Heavy-haul route failure: saturated road capacity ({effective_road_tons} tons) < "
            f"mobile transformer/crane load ({payload.mobile_transformer_gross_tons} tons)."
        )
        civil_actions.append(
            "Deploy composite bog/crane mats along haul corridor and reinforce buried culvert crossings with steel load-distribution plates."
        )
    if not overhead_ok:
        anomalies.append(
            f"Overhead line clearance violation ({payload.overhead_line_clearance_ft:.1f} ft < {req_overhead_ft:.0f} ft "
            f"for {payload.overhead_line_kv:.0f} kV line) along crane mobilization route."
        )
        ee_actions.append(
            f"De-energize and ground {payload.overhead_line_kv:.0f} kV overhead span during crane transit or assign dedicated spotter + alternate route."
        )
        mech_actions.append(
            "Re-plan crane boom travel height and verify gantry rail load rating at transformer bay."
        )

    # Risk Scoring
    risk_score = min(
        100.0,
        round(
            (30.0 if reserve_deficit_mw > 0 else 5.0)
            + (18.0 if payload.turbine_foundation_vib_mm_s >= 4.0 or payload.foundation_natural_freq_shift_pct >= 5.0 else 0.0)
            + (15.0 if payload.cooling_intake_diff_head_ft >= 2.0 else 0.0)
            + (12.0 if payload.fuel_dike_crack_detected else 0.0)
            + (15.0 if not heavy_haul_ok else 0.0)
            + (15.0 if not overhead_ok else 0.0),
            1,
        ),
    )
    risk_level = classify_risk(risk_score)

    disciplines = DisciplineActionPlan(
        ee=ee_actions or ["Maintain N-1 reserve monitoring and utility interconnect relay testing."],
        civil=civil_actions or ["Continue semi-annual turbine pedestal settlement and haul-road subgrade inspections."],
        mechanical=mech_actions or ["Maintain traveling intake screen PM and standby diesel weekly test runs."],
    )
    metrics = {
        "power_plant_id": payload.power_plant_id,
        "n_minus_1_mw": n_minus_1_mw,
        "reserve_deficit_mw": reserve_deficit_mw,
        "outage_window_approved": outage_approved,
        "effective_haul_road_capacity_tons": effective_road_tons,
        "heavy_haul_route_pass": heavy_haul_ok,
        "overhead_clearance_pass": overhead_ok,
    }
    summary, llm_enriched = synthesize_summary(
        title="Captive Power Generation, Backup Power & Heavy-Access AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        anomalies=anomalies,
        disciplines=disciplines,
        metrics=metrics,
        enable_llm=enable_llm,
    )
    return SolutionReport(
        solution_id="05-power-gen-access-ai",
        title="Captive Power Generation, Backup Power & Heavy-Access AI",
        facility=payload.facility,
        risk_score=risk_score,
        risk_level=risk_level,
        metrics=metrics,
        anomalies=anomalies,
        disciplines=disciplines,
        ai_summary=summary,
        llm_enriched=llm_enriched,
    )
