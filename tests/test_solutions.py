"""Automated test suite verifying all 5 working AI engines, CLI, API, and Confluence publisher."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from swb_ai_platform.api import (
    health,
    run_duct_bank,
    run_grounding_corrosion,
    run_power_gen_access,
    run_pump_interface,
    run_substation_envelope,
)
from swb_ai_platform.models import RiskLevel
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


class TestSWBAISolutions(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample = json.loads((ROOT / "data" / "sample_plant_telemetry.json").read_text(encoding="utf-8"))

    def test_01_duct_bank_ai_detects_clash_derating_and_infiltration(self) -> None:
        report = analyze_duct_bank(DuctBankInput(**self.sample["duct_bank"]), enable_llm=False)
        self.assertEqual(report.solution_id, "01-duct-bank-vault-ai")
        self.assertGreaterEqual(report.metrics["clash_count"], 1)
        self.assertLess(report.metrics["ampacity_derating_factor"], 0.85)
        self.assertIn(report.risk_level, {RiskLevel.HIGH, RiskLevel.CRITICAL})
        self.assertTrue(report.disciplines.ee and report.disciplines.civil and report.disciplines.mechanical)

    def test_02_substation_envelope_ai_detects_flood_and_spcc_deficit(self) -> None:
        report = analyze_substation_envelope(
            SubstationEnvelopeInput(**self.sample["substation_envelope"]), enable_llm=False
        )
        self.assertEqual(report.solution_id, "02-substation-envelope-ai")
        self.assertFalse(report.metrics["spcc_compliant"])
        self.assertFalse(report.metrics["nec_clearance_compliant"])
        self.assertEqual(report.risk_level, RiskLevel.CRITICAL)
        self.assertTrue(report.disciplines.ee and report.disciplines.civil and report.disciplines.mechanical)

    def test_03_pump_interface_ai_separates_civil_mech_ee_faults(self) -> None:
        report = analyze_pump_interface(PumpInterfaceInput(**self.sample["pump_interface"]), enable_llm=False)
        self.assertEqual(report.solution_id, "03-pump-interface-ai")
        self.assertTrue(report.metrics["hazardous_boundary_breach"])
        self.assertIn("civil_foundation_or_grout", report.metrics["diagnosed_root_causes"])
        self.assertIn("electrical_vfd_power_quality", report.metrics["diagnosed_root_causes"])
        self.assertEqual(report.risk_level, RiskLevel.CRITICAL)

    def test_04_grounding_corrosion_ai_flags_touch_voltage_cp_and_dig_conflict(self) -> None:
        report = analyze_grounding_corrosion(
            GroundingCorrosionInput(**self.sample["grounding_corrosion"]), enable_llm=False
        )
        self.assertEqual(report.solution_id, "04-grounding-corrosion-ai")
        self.assertFalse(report.metrics["cp_compliant"])
        self.assertIn("WO-2026-4412", report.metrics["dig_conflicts"])
        self.assertIn(report.risk_level, {RiskLevel.HIGH, RiskLevel.CRITICAL})

    def test_05_power_gen_access_ai_blocks_outage_and_flags_haul_route(self) -> None:
        report = analyze_power_gen_access(PowerGenAccessInput(**self.sample["power_gen_access"]), enable_llm=False)
        self.assertEqual(report.solution_id, "05-power-gen-access-ai")
        self.assertFalse(report.metrics["outage_window_approved"])
        self.assertFalse(report.metrics["heavy_haul_route_pass"])
        self.assertFalse(report.metrics["overhead_clearance_pass"])
        self.assertEqual(report.risk_level, RiskLevel.CRITICAL)

    def test_nominal_healthy_assets_score_low(self) -> None:
        healthy_duct = analyze_duct_bank(
            DuctBankInput(
                facility="Healthy Station",
                vault_id="MH-01",
                duct_x_ft=0.0,
                duct_y_ft=0.0,
                duct_depth_ft=4.0,
                soil_thermal_resistivity_c_cm_w=75.0,
                duct_fill_ratio=0.30,
                vault_water_depth_in=0.0,
                sump_cycles_per_day=1,
                differential_settlement_in=0.0,
                splice_age_years=3.0,
            ),
            enable_llm=False,
        )
        self.assertEqual(healthy_duct.risk_level, RiskLevel.LOW)

    def test_fastapi_route_handlers_directly(self) -> None:
        self.assertEqual(health()["status"], "ok")
        self.assertEqual(run_duct_bank(DuctBankInput(**self.sample["duct_bank"])).solution_id, "01-duct-bank-vault-ai")
        self.assertEqual(
            run_substation_envelope(SubstationEnvelopeInput(**self.sample["substation_envelope"])).solution_id,
            "02-substation-envelope-ai",
        )
        self.assertEqual(
            run_pump_interface(PumpInterfaceInput(**self.sample["pump_interface"])).solution_id,
            "03-pump-interface-ai",
        )
        self.assertEqual(
            run_grounding_corrosion(GroundingCorrosionInput(**self.sample["grounding_corrosion"])).solution_id,
            "04-grounding-corrosion-ai",
        )
        self.assertEqual(
            run_power_gen_access(PowerGenAccessInput(**self.sample["power_gen_access"])).solution_id,
            "05-power-gen-access-ai",
        )

    def test_cli_and_confluence_dry_run(self) -> None:
        env = {"PYTHONPATH": str(ROOT / "src")}
        cli_proc = subprocess.run(
            [sys.executable, "-m", "swb_ai_platform.cli", "--json"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        parsed = json.loads(cli_proc.stdout)
        self.assertEqual(len(parsed), 5)
        self.assertIn("MADE-UP DATA", cli_proc.stderr)

        conf_proc = subprocess.run(
            [sys.executable, str(ROOT / "confluence" / "publish_to_confluence.py"), "--dry-run"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(conf_proc.stdout.count("[DRY-RUN]"), 5)

    def test_sample_data_is_labelled_and_uses_example_names(self) -> None:
        self.assertIn("made up", self.sample["_notice"])
        for name, section in self.sample.items():
            if name != "_notice":
                self.assertTrue(section["facility"].startswith("Example "), section["facility"])


if __name__ == "__main__":
    unittest.main()
