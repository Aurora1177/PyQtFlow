"""Load / save project JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Union

from .schema import Document, Node, duplicate_subtree

PathLike = Union[str, Path]


def save_document(doc: Document, path: PathLike) -> None:
    doc.validate()
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(doc.to_dict(), f, indent=2, ensure_ascii=False)


def load_document(path: PathLike) -> Document:
    with open(path, encoding="utf-8") as f:
        raw: Dict[str, Any] = json.load(f)
    doc = Document.from_dict(raw)
    doc.validate()
    return doc


def document_from_dict(d: Dict[str, Any]) -> Document:
    doc = Document.from_dict(d)
    doc.validate()
    return doc


def clone_subtree(node: Node) -> Node:
    """Deep copy node tree (new ids)."""
    return duplicate_subtree(node)
