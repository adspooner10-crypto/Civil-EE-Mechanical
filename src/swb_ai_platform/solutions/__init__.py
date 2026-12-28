"""Working AI solution engines for the Top 5 water and sewer utility Civil/EE/Mechanical domains."""

from swb_ai_platform.solutions.duct_bank_ai import DuctBankInput, analyze_duct_bank
from swb_ai_platform.solutions.substation_envelope_ai import SubstationEnvelopeInput, analyze_substation_envelope
from swb_ai_platform.solutions.pump_interface_ai import PumpInterfaceInput, analyze_pump_interface
from swb_ai_platform.solutions.grounding_corrosion_ai import GroundingCorrosionInput, analyze_grounding_corrosion
from swb_ai_platform.solutions.power_gen_access_ai import PowerGenAccessInput, analyze_power_gen_access

__all__ = [
    "DuctBankInput",
    "analyze_duct_bank",
    "SubstationEnvelopeInput",
    "analyze_substation_envelope",
    "PumpInterfaceInput",
    "analyze_pump_interface",
    "GroundingCorrosionInput",
    "analyze_grounding_corrosion",
    "PowerGenAccessInput",
    "analyze_power_gen_access",
]
