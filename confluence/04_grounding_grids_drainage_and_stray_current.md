# 4. Grounding Grids, Site Drainage & Stray-Current Corrosion — AI Solution

**Confluence Workspace:** Engineering  
**Solution Module:** `src/swb_ai_platform/solutions/grounding_corrosion_ai.py`  
**Facility Context:** Sewerage & Water Board — Switchyards, Buried Grounding Grids & Metallic Water Mains

---

## Executive Summary
Substation electrical safety and buried water-main longevity are tightly coupled through soil resistivity, stormwater drainage, and stray currents. This AI engine implements an **IEEE 80-inspired step-and-touch voltage safety estimator**, a **stray-current / cathodic protection anomaly detector**, and a **dig-safe buried grounding-grid proximity guard** for civil excavation work orders.

---

## EE
- **AI Capability:** Computes tolerable vs. estimated touch voltage margins from fault current, clearing time, grid impedance, and degraded crushed-stone resistivity; detects cathodic protection (CP) under-protection and stray-current potential shifts.
- **What It Solves:** Eliminates lethal step-and-touch voltage hazards during ground faults and stops stray DC/AC currents from accelerating plant pipe corrosion.
- **Automated Actions:** Dispatches IEEE 81 fall-of-potential testing, deep-driven ground rod augmentation, CP rectifier tuning/drainage bonds, and energized-grounding standby permits with exothermic (Cadweld) splice kits.

## Civil
- **AI Capability:** Evaluates insulating substation gravel degradation (silt/weed contamination reducing $\rho_s$), flags stormwater ponding/erosion risk, and checks planned excavation/piling coordinates against buried copper grounding loop exclusion zones.
- **What It Solves:** Prevents weed-choked gravel from ruining yard insulation, halts sinkholes/erosion undermining utility pads, and stops backhoes from severing live copper grounding loops.
- **Automated Actions:** Schedules gravel stripping, geotextile placement, and 6-in washed #57 granite resurfacing; regrades yard swales (min 1.5% slope); issues mechanical dig HOLDs requiring GPR sweeps and vacuum daylighting.

## Mechanical
- **AI Capability:** Correlates NACE pipe-to-soil potential violations ($> -850\text{ mV CSE}$) and stray-current spikes ($\ge 100\text{ mV}$) with buried ductile-iron and steel water-main corrosion risk.
- **What It Solves:** Prevents sudden water-main blowouts and flange-joint failures caused by unmitigated galvanic/stray-current wall loss inside plant yards.
- **Automated Actions:** Triggers ultrasonic wall-thickness (UT) pipe scans, dielectric flange isolation kit verification, and valve-vault corrosion inspections.

---

## Architecture & Inputs
- **Inputs:** Soil resistivity ($\Omega\cdot\text{m}$), measured grid resistance ($\Omega$), fault current (kA), clearing time (s), gravel depth & silt/weed contamination %, pipe-to-soil potential (mV CSE), stray-current shift (mV), ponding flag, grid bounding box, and planned excavation coordinates.
- **Outputs:** Standardized `SolutionReport` JSON (`effective_surface_rho_ohm_m`, `tolerable_touch_v`, `estimated_touch_v`, `touch_safety_margin_pct`, `cp_compliant`, `dig_conflicts`, and EE/Civil/Mechanical action lists).
