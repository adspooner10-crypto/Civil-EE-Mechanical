# 2. Substations, Switchgear Buildings & Flood/Containment Envelopes — AI Solution

**Confluence Workspace:** Engineering  
**Solution Module:** `src/swb_ai_platform/solutions/substation_envelope_ai.py`  
**Facility Context:** Sewerage & Water Board — Substations, MCC Rooms & Storm Resilience

---

## Executive Summary
Switchgear buildings, MCC rooms, and transformer yards must stay energized through severe storm surge while meeting strict EPA SPCC secondary oil containment and NEC working-clearance standards. This AI engine continuously evaluates **flood-surge freeboard margins**, **SPCC volumetric containment compliance**, **concrete equipment pad degradation**, and **electrical-room environmental controls**.

---

## EE
- **AI Capability:** Tracks real-time switchgear inundation margin against NOAA/storm surge forecasts, enforces NEC 110.26 / 110.34 working-clearance rules during tight pump-house retrofits, and flags high-humidity condensation tracking risk on medium-voltage busbars.
- **What It Solves:** Eliminates catastrophic wet-switchgear arcs, unsafe arc-flash egress paths, and unmonitored busbar insulation breakdown.
- **Automated Actions:** Stages pre-storm feeder transfers to elevated backup buses, triggers remote-racking requirements where clearances are constrained, and verifies cubicle space-heater operation.

## Civil
- **AI Capability:** Computes exact EPA SPCC basin capacity against 110% of the largest transformer's oil volume plus 25-year, 24-hour storm freeboard; scores concrete pad crack width and spalling severity; checks ASCE 24 critical-facility freeboard ($\text{BFE} + 2\text{ ft}$).
- **What It Solves:** Prevents regulatory oil-spill violations, structural transformer pad failures, and floodwater intrusion through bus-duct or conduit wall penetrations.
- **Automated Actions:** Specifies containment dike raises or remote holding vaults, epoxy structural pad restoration, floodwall elevation retrofits, and watertight bulkhead resealing.

## Mechanical
- **AI Capability:** Detects oil-water separator turbidity drift (>25 NTU), monitors floodgate EPDM compression seal degradation, and correlates electrical-room HVAC/dehumidification performance with relative humidity alarms.
- **What It Solves:** Prevents sheen/oil discharges into stormwater systems, jammed floodgates during hurricane mobilization, and HVAC failures inside sealed switchgear rooms.
- **Automated Actions:** Dispatches coalescing-plate cleaning, oil-stop float replacement, floodgate actuator pressure tests, and desiccant dehumidifier maintenance.

---

## Architecture & Inputs
- **Inputs:** Floor elevation, BFE, forecast surge, floodgate seal health, transformer oil volume, containment basin geometry, 25-yr rainfall, separator turbidity, concrete pad crack/spalling metrics, NEC clearance, voltage, and room RH%.
- **Outputs:** Standardized `SolutionReport` JSON (`surge_margin_ft`, `asce24_freeboard_gap_ft`, `spcc_compliant`, `spcc_deficit_gal`, `nec_clearance_compliant`, and EE/Civil/Mechanical action lists).
