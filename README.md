# Civil / EE / Mechanical — Water and Sewer Utility AI Platform

> **Repository Naming Note:** GitHub repository names cannot contain `/` characters, so this repository is named `Civil-EE-Mechanical` to house the **Civil / EE / Mechanical** engineering AI solutions.

Working, runnable AI diagnostic engines and Confluence documentation for the **Top 5 Civil–Electrical–Mechanical infrastructure domains** at a municipal water and sewer utility (water treatment plants, wastewater headworks, drainage pumping stations, substations, and captive power stations).

> **Made-up data.** Every facility, equipment ID and reading in this repo is fictional, including the HIGH and CRITICAL results you see when you run it. Nothing here describes a real utility or site. This is a demonstration, not engineering advice, so don't use it to make decisions about real equipment.

## The Five Working AI Solutions

| # | Domain | Python Engine | Confluence Page (Engineering Workspace) |
|---|---|---|---|
| 1 | **Underground Duct Banks, Cable Trenches & Electrical Vaults** | `src/swb_ai_platform/solutions/duct_bank_ai.py` | `confluence/01_underground_duct_banks_and_vaults.md` |
| 2 | **Substations, Switchgear Buildings & Flood/Containment Envelopes** | `src/swb_ai_platform/solutions/substation_envelope_ai.py` | `confluence/02_substations_switchgear_and_flood_envelopes.md` |
| 3 | **Pump Station Process-Interface, H2S Corrosion & Seal Integrity** | `src/swb_ai_platform/solutions/pump_interface_ai.py` | `confluence/03_pump_station_civil_ee_mechanical_interfaces.md` |
| 4 | **Grounding Grids, Site Drainage & Stray-Current Corrosion** | `src/swb_ai_platform/solutions/grounding_corrosion_ai.py` | `confluence/04_grounding_grids_drainage_and_stray_current.md` |
| 5 | **Captive Power Generation, Backup Power & Heavy-Access Infrastructure** | `src/swb_ai_platform/solutions/power_gen_access_ai.py` | `confluence/05_power_generation_backup_and_heavy_access.md` |

Every solution produces a unified `SolutionReport` with risk scoring, anomaly detection, quantitative engineering metrics, and separate action plans under the subtitles **EE**, **Civil**, and **Mechanical**—plus optional Gemini LLM executive synthesis when `GEMINI_API_KEY` is configured.

## Quick Start

Install it first, with Python 3.10 or later:
```bash
pip install -e . uvicorn
```

### 1. Run all 5 AI engines on the made-up sample data
```bash
PYTHONPATH=src python3 -m swb_ai_platform.cli
```

The sample data carries a notice that it's made up, and the program prints that notice with the results. With `--json`, the notice goes to stderr so the JSON stays clean.

### 2. Run the automated test suite
```bash
python3 -m unittest discover -s tests -v
```

### 3. Run the FastAPI microservice
```bash
PYTHONPATH=src uvicorn swb_ai_platform.api:app --reload
```

### 4. Publish all 5 pages to Confluence (Engineering Workspace)
```bash
# Dry-run XHTML generation first
python3 confluence/publish_to_confluence.py --dry-run

# Publish to Confluence Cloud (Engineering space)
export CONFLUENCE_BASE_URL="https://<your-domain>.atlassian.net"
export CONFLUENCE_EMAIL="you@company.com"
export CONFLUENCE_API_TOKEN="<your-atlassian-api-token>"
export CONFLUENCE_SPACE_KEY="Engineering"
python3 confluence/publish_to_confluence.py
```
