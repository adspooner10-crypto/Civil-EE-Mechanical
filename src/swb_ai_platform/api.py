"""FastAPI microservice exposing all five Civil/EE/Mechanical AI engines."""

from __future__ import annotations

from fastapi import FastAPI

from swb_ai_platform.models import SolutionReport
from swb_ai_platform.solutions import (
    DuctBankInput,
    GroundingCorrosionInput,
    PowerGenAccessInput,
    PumpInterfaceInput,
    SubstationEnvelopeInput,
    analyze_duct_bank,
    analyze_grounding_corrosion,
    analyze_power_gen_access,
    analyze_pump_interface,
    analyze_substation_envelope,
)

app = FastAPI(
    title="Civil / EE / Mechanical AI Platform",
    description="Working AI diagnostic engines for water and sewer utility power, civil, and mechanical infrastructure.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "platform": "Civil-EE-Mechanical"}


@app.post("/api/v1/solutions/duct-bank", response_model=SolutionReport)
def run_duct_bank(payload: DuctBankInput) -> SolutionReport:
    return analyze_duct_bank(payload)


@app.post("/api/v1/solutions/substation-envelope", response_model=SolutionReport)
def run_substation_envelope(payload: SubstationEnvelopeInput) -> SolutionReport:
    return analyze_substation_envelope(payload)


@app.post("/api/v1/solutions/pump-interface", response_model=SolutionReport)
def run_pump_interface(payload: PumpInterfaceInput) -> SolutionReport:
    return analyze_pump_interface(payload)


@app.post("/api/v1/solutions/grounding-corrosion", response_model=SolutionReport)
def run_grounding_corrosion(payload: GroundingCorrosionInput) -> SolutionReport:
    return analyze_grounding_corrosion(payload)


@app.post("/api/v1/solutions/power-gen-access", response_model=SolutionReport)
def run_power_gen_access(payload: PowerGenAccessInput) -> SolutionReport:
    return analyze_power_gen_access(payload)
