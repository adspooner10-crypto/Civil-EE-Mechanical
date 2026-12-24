# 1. Underground Duct Banks, Cable Trenches & Electrical Vaults — AI Solution

**Confluence Workspace:** Engineering  
**Solution Module:** `src/swb_ai_platform/solutions/duct_bank_ai.py`  
**Facility Context:** Sewerage & Water Board — Subsurface Power & SCADA Distribution

---

## Executive Summary
Subsurface duct banks and electrical vaults at water and wastewater plants sit inside high-water-table soils congested with force mains, water mains, chemical lines, and legacy cables. This AI solution combines **3D spatial utility clash detection**, **Neher-McGrath thermal resistivity ampacity derating**, and a **logistic infiltration/settlement fault-probability model** to predict underground feeder failures before outages occur.

---

## EE
- **AI Capability:** Computes real-time ampacity derating factors from soil thermal resistivity ($\rho$) and duct fill ratios, plus splice flood-fault probability based on standing water and splice age.
- **What It Solves:** Prevents thermal runaway on 13.8 kV / 4.16 kV feeders, identifies submerged splices prone to partial discharge/water-treeing, and verifies electromagnetic/thermal separation near legacy 25 Hz cables.
- **Automated Actions:** Generates feeder derating caps, parallel duct-bank load-shift recommendations, and partial-discharge inspection work orders.

## Civil
- **AI Capability:** Runs 3D bounding-box clearance checks against GIS/BIM buried utility records and correlates differential soil settlement telemetry with conduit shear thresholds at vault wall penetrations.
- **What It Solves:** Stops excavation strikes on undocumented sewer/water/gas lines, flags cracked or sheared conduits, and detects vault wall/joint infiltration early.
- **Automated Actions:** Recommends vacuum hydro-excavation (potholing), fluidized thermal backfill ($\rho \le 60\text{ }^\circ\text{C}\cdot\text{cm/W}$), polyurethane grout injection, and flexible deflection couplings.

## Mechanical
- **AI Capability:** Monitors vault sump pump cycle frequency and cumulative runtime to catch short-cycling, failing discharge check valves, and thermal buildup in confined vaults.
- **What It Solves:** Prevents undetected vault flooding caused by stuck check valves or single-float failures and protects crews during confined-space entry.
- **Automated Actions:** Triggers check-valve tear-downs, duplex lead/lag float upgrades, portable dehumidification/cooling blower staging, and pipe thrust-block coordination during trenching.

---

## Architecture & Inputs
- **Inputs:** Vault coordinates, duct depth, voltage/ampacity, backfill resistivity, vault water sensor depth, sump duty cycles, differential settlement, splice age, and nearby buried utility geometry.
- **Outputs:** Standardized `SolutionReport` JSON (`risk_score`, `risk_level`, `clashes`, `effective_ampacity_a`, `splice_fault_probability_pct`, and per-discipline action plans for EE, Civil, and Mechanical).
