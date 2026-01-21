# core/mapping.py
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Tuple


DEFAULT_MAPPING: Dict[str, str] = {
    "tls": "REQ-001",
    "certificate": "REQ-002",
    "tanúsítvány": "REQ-002",
    "auth": "REQ-003",
}


def get_app_data_dir(app_name: str = "DocOpsAssistant") -> Path:
    """
    Windows: %LOCALAPPDATA%\\DocOpsAssistant
    Egyéb: ~/.local/share/DocOpsAssistant (fallback)
    Felülbírálható: DOCOPS_DATA_DIR env var
    """
    override = os.getenv("DOCOPS_DATA_DIR")
    if override:
        p = Path(override).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    localapp = os.getenv("LOCALAPPDATA")
    if localapp:
        p = Path(localapp) / app_name
        p.mkdir(parents=True, exist_ok=True)
        return p

    # fallback (pl. nem Windows vagy nincs LOCALAPPDATA)
    p = Path.home() / ".local" / "share" / app_name
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_mapping_file() -> Path:
    return get_app_data_dir() / "mappings.json"


def load_mapping() -> Dict[str, str]:
    mapping_file = get_mapping_file()
    if mapping_file.exists():
        try:
            data = json.loads(mapping_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {
                    str(k).strip().lower(): str(v).strip()
                    for k, v in data.items()
                    if str(k).strip() and str(v).strip()
                }
        except Exception:
            pass
    return dict(DEFAULT_MAPPING)


def save_mapping(mapping: Dict[str, str]) -> None:
    mapping_file = get_mapping_file()
    clean = {
        str(k).strip().lower(): str(v).strip()
        for k, v in (mapping or {}).items()
        if str(k).strip() and str(v).strip()
    }
    mapping_file.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")


def suggest_requirement_ids(findings: List[Dict[str, Any]], mapping: Dict[str, str]) -> List[Tuple[str, int]]:
    counts: Dict[str, int] = {}
    mp = mapping or {}

    for it in findings or []:
        kw = str(it.get("keyword", "")).strip().lower()
        if not kw:
            continue
        if kw in mp:
            req = mp[kw]
            counts[req] = counts.get(req, 0) + 1

    return sorted(counts.items(), key=lambda x: x[1], reverse=True)
