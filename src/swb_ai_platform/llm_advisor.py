"""Optional Gemini LLM advisor with deterministic offline fallback.

If GEMINI_API_KEY is present in the environment, enriches structured engineering
diagnostics with an executive remediation brief using the Gemini REST API
(zero third-party HTTP dependencies). Otherwise, returns a deterministic,
structured engineering synthesis so every solution works out-of-the-box offline.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from swb_ai_platform.models import DisciplineActionPlan, RiskLevel


def synthesize_summary(
    *,
    title: str,
    facility: str,
    risk_score: float,
    risk_level: RiskLevel,
    anomalies: list[str],
    disciplines: DisciplineActionPlan,
    metrics: dict[str, Any],
    enable_llm: bool = True,
) -> tuple[str, bool]:
    """Return (summary_text, llm_enriched)."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if enable_llm and api_key:
        prompt = (
            f"You are a principal Civil/EE/Mechanical plant reliability engineer at a municipal "
            f"water and sewer utility. Summarize the following diagnostic in 3 concise sentences "
            f"prioritizing safety, uptime, and cross-discipline coordination.\n\n"
            f"Module: {title}\nFacility: {facility}\nRisk: {risk_level.value} ({risk_score:.1f}/100)\n"
            f"Anomalies: {json.dumps(anomalies)}\n"
            f"EE Actions: {json.dumps(disciplines.ee)}\n"
            f"Civil Actions: {json.dumps(disciplines.civil)}\n"
            f"Mechanical Actions: {json.dumps(disciplines.mechanical)}\n"
            f"Key Metrics: {json.dumps(metrics)}\n"
        )
        text = _call_gemini(api_key, prompt)
        if text:
            return text, True

    top_issue = anomalies[0] if anomalies else "All monitored parameters are within nominal operating thresholds."
    ee_first = disciplines.ee[0] if disciplines.ee else "No immediate EE intervention."
    civil_first = disciplines.civil[0] if disciplines.civil else "No immediate Civil intervention."
    mech_first = disciplines.mechanical[0] if disciplines.mechanical else "No immediate Mechanical intervention."

    summary = (
        f"[{risk_level.value} | {risk_score:.1f}/100] {facility} — {title}: {top_issue} "
        f"Priority coordination -> EE: {ee_first} | Civil: {civil_first} | Mechanical: {mech_first}"
    )
    return summary, False


def _call_gemini(api_key: str, prompt: str, model: str = "gemini-2.5-flash") -> str | None:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        candidates = body.get("candidates") or []
        if not candidates:
            return None
        parts = candidates[0].get("content", {}).get("parts", [])
        return " ".join(p.get("text", "").strip() for p in parts if p.get("text")).strip() or None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
        return None
