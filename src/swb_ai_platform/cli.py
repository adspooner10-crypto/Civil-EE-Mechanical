"""Unified CLI runner for the five water and sewer utility Civil/EE/Mechanical AI solutions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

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


def run_all(telemetry_path: Path, enable_llm: bool = False) -> list[SolutionReport]:
    raw = json.loads(telemetry_path.read_text(encoding="utf-8"))
    return [
        analyze_duct_bank(DuctBankInput(**raw["duct_bank"]), enable_llm=enable_llm),
        analyze_substation_envelope(SubstationEnvelopeInput(**raw["substation_envelope"]), enable_llm=enable_llm),
        analyze_pump_interface(PumpInterfaceInput(**raw["pump_interface"]), enable_llm=enable_llm),
        analyze_grounding_corrosion(GroundingCorrosionInput(**raw["grounding_corrosion"]), enable_llm=enable_llm),
        analyze_power_gen_access(PowerGenAccessInput(**raw["power_gen_access"]), enable_llm=enable_llm),
    ]


def main() -> int:
    default_data = Path(__file__).resolve().parents[2] / "data" / "sample_plant_telemetry.json"
    parser = argparse.ArgumentParser(description="Run Civil/EE/Mechanical AI diagnostics for water and sewer utility assets.")
    parser.add_argument("--data", type=Path, default=default_data, help="Path to telemetry JSON.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON.")
    parser.add_argument("--enable-llm", action="store_true", help="Use GEMINI_API_KEY if configured.")
    args = parser.parse_args()

    reports = run_all(args.data, enable_llm=args.enable_llm)
    # The bundled sample file says it is made up. Show that with the results; stderr keeps --json parseable.
    notice = json.loads(args.data.read_text(encoding="utf-8")).get("_notice")
    if notice:
        print(f"MADE-UP DATA: {notice}", file=sys.stderr if args.as_json else sys.stdout)
    if args.as_json:
        print(json.dumps([r.model_dump() for r in reports], indent=2))
        return 0

    for report in reports:
        print("=" * 88)
        print(f"{report.solution_id} | {report.title}")
        print(f"Facility: {report.facility} | Risk: {report.risk_level.value} ({report.risk_score}/100)")
        print(f"AI Summary: {report.ai_summary}")
        print("  [EE]")
        for item in report.disciplines.ee:
            print(f"    - {item}")
        print("  [Civil]")
        for item in report.disciplines.civil:
            print(f"    - {item}")
        print("  [Mechanical]")
        for item in report.disciplines.mechanical:
            print(f"    - {item}")
    print("=" * 88)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
