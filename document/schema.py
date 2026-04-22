"""Document model: nested nodes (UIOTOS-style pages as folders) and style bundle."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Literal, Optional

NodeType = Literal["frame", "label", "button", "combo", "scroll", "table"]
LayoutMode = Literal["none", "vbox", "hbox"]


@dataclass
class NodeStyle:
    background_color: str = "#ffffff"
    border_color: str = "#d9d9d9"
    border_width: int = 0
    border_radius: int = 0
    shadow_enabled: bool = False
    text_color: str = "#262626"
    font_size: int = 13
    font_weight: str = "normal"
    qss_extra: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "NodeStyle":
        if not d:
            return cls()
        return cls(
            background_color=str(d.get("background_color", "#ffffff")),
            border_color=str(d.get("border_color", "#d9d9d9")),
            border_width=int(d.get("border_width", 0)),
            border_radius=int(d.get("border_radius", 0)),
            shadow_enabled=bool(d.get("shadow_enabled", False)),
            text_color=str(d.get("text_color", "#262626")),
            font_size=int(d.get("font_size", 13)),
            font_weight=str(d.get("font_weight", "normal")),
            qss_extra=str(d.get("qss_extra", "")),
        )


@dataclass
class Node:
    id: str
    type: str
    tag: str
    x: float
    y: float
    w: float
    h: float
    tool_tip: str = ""
    text: str = ""
    layout_mode: str = "none"
    page_id: str = ""
    display_ref: str = ""
    user_data: Dict[str, Any] = field(default_factory=dict)
    style: NodeStyle = field(default_factory=NodeStyle)
    children: List["Node"] = field(default_factory=list)

    @staticmethod
    def new_id() -> str:
        return str(uuid.uuid4())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "tag": self.tag,
            "x": self.x,
            "y": self.y,
            "w": self.w,
            "h": self.h,
            "tool_tip": self.tool_tip,
            "text": self.text,
            "layout_mode": self.layout_mode,
            "page_id": self.page_id,
            "display_ref": self.display_ref,
            "user_data": dict(self.user_data),
            "style": self.style.to_dict(),
            "children": [c.to_dict() for c in self.children],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Node":
        style = NodeStyle.from_dict(d.get("style") or {})
        children_raw = d.get("children") or []
        children = [cls.from_dict(c) for c in children_raw]
        return cls(
            id=str(d.get("id") or cls.new_id()),
            type=str(d.get("type", "frame")),
            tag=str(d.get("tag", "node")),
            x=float(d.get("x", 0)),
            y=float(d.get("y", 0)),
            w=float(d.get("w", 100)),
            h=float(d.get("h", 100)),
            tool_tip=str(d.get("tool_tip", "")),
            text=str(d.get("text", "")),
            layout_mode=str(d.get("layout_mode", "none")),
            page_id=str(d.get("page_id", "")),
            display_ref=str(d.get("display_ref", "")),
            user_data=dict(d.get("user_data") or {}),
            style=style,
            children=children,
        )

    def validate(self) -> None:
        if self.type not in ("frame", "label", "button", "combo", "scroll", "table"):
            raise ValueError(f"Invalid node type: {self.type}")
        if self.layout_mode not in ("none", "vbox", "hbox"):
            raise ValueError(f"Invalid layout_mode: {self.layout_mode}")
        if self.w < 1 or self.h < 1:
            raise ValueError("Node width/height must be >= 1")
        for c in self.children:
            c.validate()


@dataclass
class Document:
    version: int = 1
    root: Node = field(default_factory=lambda: _default_root())
    meta: Dict[str, Any] = field(default_factory=dict)
    graph: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "root": self.root.to_dict(),
            "meta": dict(self.meta),
            "graph": dict(self.graph),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Document":
        root = Node.from_dict(d["root"]) if d.get("root") else _default_root()
        return cls(
            version=int(d.get("version", 1)),
            root=root,
            meta=dict(d.get("meta") or {}),
            graph=dict(d.get("graph") or {}),
        )

    def validate(self) -> None:
        self.root.validate()


def _default_root() -> Node:
    return Node(
        id=Node.new_id(),
        type="frame",
        tag="root",
        x=0,
        y=0,
        w=900,
        h=600,
        text="",
        layout_mode="none",
        style=NodeStyle(
            background_color="#f0f2f5",
            border_width=0,
        ),
        children=[],
    )


def new_empty_document() -> Document:
    return Document(root=_default_root())


def remap_node_ids(node: Node) -> None:
    """Assign fresh UUIDs for node and all descendants (in-place)."""

    def walk(n: Node) -> None:
        n.id = Node.new_id()
        for c in n.children:
            walk(c)

    walk(node)


def duplicate_subtree(node: Node) -> Node:
    """Deep copy with new ids."""
    copy = Node.from_dict(node.to_dict())
    remap_node_ids(copy)
    return copy
