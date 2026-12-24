#!/usr/bin/env python3
"""Publish the five Civil/EE/Mechanical AI Solution pages to Confluence Cloud (Engineering space).

Usage:
    export CONFLUENCE_BASE_URL="https://<your-domain>.atlassian.net"
    export CONFLUENCE_EMAIL="you@company.com"
    export CONFLUENCE_API_TOKEN="<atlassian-api-token>"
    export CONFLUENCE_SPACE_KEY="ENG"   # or space name "Engineering"
    python3 confluence/publish_to_confluence.py --dry-run
    python3 confluence/publish_to_confluence.py
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PAGES = [
    (
        "01_underground_duct_banks_and_vaults.md",
        "AI Solution 1: Underground Duct Banks, Cable Trenches & Electrical Vaults (EE / Civil / Mechanical)",
    ),
    (
        "02_substations_switchgear_and_flood_envelopes.md",
        "AI Solution 2: Substations, Switchgear Buildings & Flood/Containment Envelopes (EE / Civil / Mechanical)",
    ),
    (
        "03_pump_station_civil_ee_mechanical_interfaces.md",
        "AI Solution 3: Pump Station Process-Interface, H2S Corrosion & Seal Integrity (EE / Civil / Mechanical)",
    ),
    (
        "04_grounding_grids_drainage_and_stray_current.md",
        "AI Solution 4: Grounding Grids, Site Drainage & Stray-Current Corrosion (EE / Civil / Mechanical)",
    ),
    (
        "05_power_generation_backup_and_heavy_access.md",
        "AI Solution 5: Captive Power Generation, Backup Power & Heavy-Access Infrastructure (EE / Civil / Mechanical)",
    ),
]


def markdown_to_confluence_storage(md_text: str) -> str:
    """Convert structured Markdown into clean Confluence Storage Format (XHTML)."""
    lines = md_text.splitlines()
    out: list[str] = []
    in_list = False

    def inline_fmt(text: str) -> str:
        escaped = html.escape(text)
        escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
        escaped = re.sub(r"`(.+?)`", r"<code>\1</code>", escaped)
        return escaped

    for raw in lines:
        line = raw.strip()
        if not line:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if line == "---":
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("<hr />")
            continue
        if line.startswith("# "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h1>{inline_fmt(line[2:])}</h1>")
        elif line.startswith("## "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h2>{inline_fmt(line[3:])}</h2>")
        elif line.startswith("### "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h3>{inline_fmt(line[4:])}</h3>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_fmt(line[2:])}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{inline_fmt(line)}</p>")

    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def _api_request(base_url: str, path: str, auth_header: str, method: str = "GET", body: dict | None = None) -> dict:
    url = f"{base_url.rstrip('/')}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": auth_header,
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def resolve_or_create_space_id(
    base_url: str, auth_header: str, space_hint: str, create_key: str = "ENG"
) -> tuple[str, str]:
    """Resolve a Confluence v2 spaceId by key or name; create the space if missing."""
    resp = _api_request(base_url, "/wiki/api/v2/spaces?limit=250", auth_header)
    for space in resp.get("results", []):
        if (
            space.get("key", "").lower() == space_hint.lower()
            or space.get("name", "").lower() == space_hint.lower()
        ):
            return str(space["id"]), str(space["key"])

    # Space does not exist yet — create it via Confluence REST API v1
    created = _api_request(
        base_url,
        "/wiki/rest/api/space",
        auth_header,
        method="POST",
        body={
            "key": create_key,
            "name": space_hint,
            "description": {
                "plain": {
                    "value": "Engineering workspace for Civil, Electrical (EE), and Mechanical AI solutions.",
                    "representation": "plain",
                }
            },
        },
    )
    print(f"Created Confluence space: {created.get('name')} (key={created.get('key')})")
    # Fetch v2 spaceId for the newly created space
    resp2 = _api_request(base_url, f"/wiki/api/v2/spaces?keys={urllib.parse.quote(create_key)}", auth_header)
    results = resp2.get("results", [])
    if not results:
        raise RuntimeError(f"Space '{create_key}' was created but could not be resolved in v2 API.")
    return str(results[0]["id"]), str(results[0]["key"])


def find_existing_page(base_url: str, auth_header: str, space_id: str, title: str) -> dict | None:
    q = urllib.parse.urlencode({"space-id": space_id, "title": title, "limit": 5})
    resp = _api_request(base_url, f"/wiki/api/v2/pages?{q}", auth_header)
    for page in resp.get("results", []):
        if page.get("title") == title:
            return page
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish Civil/EE/Mechanical AI pages to Confluence.")
    parser.add_argument("--dry-run", action="store_true", help="Render Confluence XHTML locally without making API calls.")
    parser.add_argument("--space", default=os.getenv("CONFLUENCE_SPACE_KEY", "Engineering"), help="Confluence space key or name.")
    args = parser.parse_args()

    conf_dir = Path(__file__).resolve().parent

    if args.dry_run:
        for fname, title in PAGES:
            xhtml = markdown_to_confluence_storage((conf_dir / fname).read_text(encoding="utf-8"))
            print(f"[DRY-RUN] Space='{args.space}' | Title='{title}' | XHTML bytes={len(xhtml)}")
        return 0

    base_url = os.getenv("CONFLUENCE_BASE_URL", "").strip()
    email = os.getenv("CONFLUENCE_EMAIL", "").strip()
    token = os.getenv("CONFLUENCE_API_TOKEN", "").strip()
    if not (base_url and email and token):
        print(
            "ERROR: Set CONFLUENCE_BASE_URL, CONFLUENCE_EMAIL, and CONFLUENCE_API_TOKEN to publish.",
            file=sys.stderr,
        )
        return 2

    basic = base64.b64encode(f"{email}:{token}".encode("utf-8")).decode("ascii")
    auth_header = f"Basic {basic}"
    space_id, space_key = resolve_or_create_space_id(base_url, auth_header, args.space)
    print(f"Target Space: {args.space} (key={space_key}, id={space_id}) -> {base_url.rstrip('/')}/wiki/spaces/{space_key}")

    for fname, title in PAGES:
        xhtml = markdown_to_confluence_storage((conf_dir / fname).read_text(encoding="utf-8"))
        existing = find_existing_page(base_url, auth_header, space_id, title)
        try:
            if existing:
                next_ver = int(existing.get("version", {}).get("number", 1)) + 1
                payload = {
                    "id": str(existing["id"]),
                    "status": "current",
                    "title": title,
                    "body": {"representation": "storage", "value": xhtml},
                    "version": {"number": next_ver, "message": "Updated by SWB Civil/EE/Mechanical AI publisher"},
                }
                result = _api_request(
                    base_url,
                    f"/wiki/api/v2/pages/{existing['id']}",
                    auth_header,
                    method="PUT",
                    body=payload,
                )
                action = "Updated"
            else:
                payload = {
                    "spaceId": space_id,
                    "status": "current",
                    "title": title,
                    "body": {"representation": "storage", "value": xhtml},
                }
                result = _api_request(base_url, "/wiki/api/v2/pages", auth_header, method="POST", body=payload)
                action = "Published"
            page_url = result.get("_links", {}).get("webui", "")
            print(f"{action}: {title} -> {base_url.rstrip('/')}/wiki{page_url}")
        except urllib.error.HTTPError as exc:
            print(
                f"Failed publishing '{title}': HTTP {exc.code} {exc.read().decode('utf-8', errors='replace')}",
                file=sys.stderr,
            )
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
