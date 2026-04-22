"""Load style presets (JSON node subtrees) shipped with the designer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from ..document.schema import Document, Node, duplicate_subtree

_MANIFEST_NAME = "manifest.json"


def get_library_dir() -> Path:
    return Path(__file__).resolve().parent


def list_presets() -> List[Dict[str, Any]]:
    manifest = get_library_dir() / _MANIFEST_NAME
    if not manifest.exists():
        return []
    with open(manifest, encoding="utf-8") as f:
        data = json.load(f)
    return list(data.get("presets") or [])


def load_preset(preset_file: str) -> Node:
    """Load preset node tree from filename relative to library folder."""
    path = get_library_dir() / preset_file
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    node = Node.from_dict(raw)
    return duplicate_subtree(node)


def load_preset_document(preset_file: str) -> Document:
    """Load a full saved project JSON (version + root + meta + graph)."""
    path = get_library_dir() / preset_file
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    doc = Document.from_dict(raw)
    doc.validate()
    return doc
