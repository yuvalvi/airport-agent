"""Live FAA National Airspace System status (public, no key), cached for 5 minutes."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET

import httpx

NAS_URL = "https://nasstatus.faa.gov/api/airport-status-information"
_CACHE: dict[str, tuple[float, ET.Element]] = {}
TTL_S = 300


def _feed() -> ET.Element:
    hit = _CACHE.get("feed")
    if hit and time.time() - hit[0] < TTL_S:
        return hit[1]
    r = httpx.get(NAS_URL, timeout=20, headers={"User-Agent": "airport-agent/0.1"})
    r.raise_for_status()
    root = ET.fromstring(r.content)
    _CACHE["feed"] = (time.time(), root)
    return root


def _flatten(el: ET.Element, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for child in el:
        key = f"{prefix}{child.tag}"
        for k, v in child.attrib.items():
            out[f"{key}.{k}"] = v
        if len(child):
            out.update(_flatten(child, key + "."))
        elif child.text and child.text.strip():
            out[key] = child.text.strip()
    return out


def airport_status(iata: str) -> dict:
    """Current FAA delay programs, ground stops and closures for one airport."""
    code = iata.upper()
    try:
        root = _feed()
    except (httpx.HTTPError, ET.ParseError) as e:
        return {"airport": code, "available": False, "error": f"FAA NAS status unavailable: {e}"}
    events = []
    for dt in root.iter("Delay_type"):
        kind = (dt.findtext("Name") or "").strip()
        for item in dt.iter():
            if item.findtext("ARPT", "").strip().upper() == code:
                detail = _flatten(item)
                detail.pop("ARPT", None)
                events.append({"type": kind, **detail})
    return {
        "airport": code,
        "available": True,
        "updated": (root.findtext("Update_Time") or "").strip(),
        "events": events,
        "summary": "No active FAA delay programs or closures." if not events else f"{len(events)} active item(s).",
    }
