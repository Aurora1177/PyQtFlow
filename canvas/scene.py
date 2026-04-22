"""Scene syncing document tree to graphics items (nested coordinates)."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import QRectF
from PyQt6.QtWidgets import QGraphicsScene

from .items import NodeGraphicsItem
from ..document.schema import Document, Node


def find_node_with_parent(root: Node, node_id: str) -> Tuple[Optional[Node], Optional[Node]]:
    def walk(n: Node, parent: Optional[Node]) -> Tuple[Optional[Node], Optional[Node]]:
        if n.id == node_id:
            return n, parent
        for c in n.children:
            found, par = walk(c, n)
            if found is not None:
                return found, par
        return None, None

    return walk(root, None)


class DesignerScene(QGraphicsScene):
    def __init__(self, on_structure_changed: Optional[Callable[[], None]] = None):
        super().__init__()
        self._doc: Optional[Document] = None
        self._items: Dict[str, NodeGraphicsItem] = {}
        self._on_structure_changed = on_structure_changed
        self._syncing = False

    def set_document(self, doc: Document) -> None:
        self._doc = doc
        self.rebuild_from_document()

    def document(self) -> Optional[Document]:
        return self._doc

    def rebuild_from_document(self) -> None:
        if not self._doc:
            return
        self._syncing = True
        self.clear()
        self._items.clear()
        root = self._doc.root

        def visit(n: Node, parent: Optional[Node], pax: float, pay: float) -> None:
            ax = pax + n.x if parent is not None else n.x
            ay = pay + n.y if parent is not None else n.y
            rect = QRectF(0, 0, max(float(n.w), 1.0), max(float(n.h), 1.0))
            is_root = parent is None
            item = NodeGraphicsItem(
                n.id,
                rect,
                is_root=is_root,
                on_geometry_committed=None if is_root else self._make_commit_handler(n.id),
            )
            item.setPos(ax, ay)
            self.addItem(item)
            self._items[n.id] = item
            for c in n.children:
                visit(c, n, ax, ay)

        visit(root, None, 0.0, 0.0)
        self._syncing = False
        self.setSceneRect(self.itemsBoundingRect().adjusted(-20, -20, 20, 20))

    def _make_commit_handler(self, node_id: str):
        def handler(item: NodeGraphicsItem) -> None:
            self._commit_item_geometry(node_id, item)

        return handler

    def _commit_item_geometry(self, node_id: str, item: NodeGraphicsItem) -> None:
        if self._syncing or not self._doc:
            return
        node, parent = find_node_with_parent(self._doc.root, node_id)
        if node is None:
            return
        scene_pos = item.scenePos()
        rect = item.rect()
        nw = float(rect.width())
        nh = float(rect.height())
        if parent is None:
            node.x = float(scene_pos.x())
            node.y = float(scene_pos.y())
        else:
            p_item = self._items.get(parent.id)
            if p_item:
                p_pos = p_item.scenePos()
                node.x = float(scene_pos.x() - p_pos.x())
                node.y = float(scene_pos.y() - p_pos.y())
            else:
                node.x = float(scene_pos.x())
                node.y = float(scene_pos.y())
        node.w = nw
        node.h = nh
        self._sync_all_positions()
        if self._on_structure_changed:
            self._on_structure_changed()

    def _sync_all_positions(self) -> None:
        if not self._doc:
            return
        self._syncing = True

        def visit(n: Node, parent: Optional[Node], pax: float, pay: float) -> None:
            ax = pax + n.x if parent is not None else n.x
            ay = pay + n.y if parent is not None else n.y
            it = self._items.get(n.id)
            if it:
                it.setPos(ax, ay)
            for c in n.children:
                visit(c, n, ax, ay)

        visit(self._doc.root, None, 0.0, 0.0)
        self._syncing = False

    def refresh_node_item(self, node_id: str) -> None:
        """After property panel edits, sync item geometry from document."""
        if not self._doc or self._syncing:
            return
        node, parent = find_node_with_parent(self._doc.root, node_id)
        if node is None:
            return
        item = self._items.get(node_id)
        if item is None:
            return
        if parent is None:
            ax, ay = node.x, node.y
        else:
            p_item = self._items.get(parent.id)
            if p_item:
                p = p_item.scenePos()
                ax, ay = p.x() + node.x, p.y() + node.y
            else:
                ax, ay = node.x, node.y
        self._syncing = True
        item.refresh_from_node(node, ax, ay)
        self._syncing = False
        self._sync_all_positions()

    def select_node_ids(self, ids: List[str]) -> None:
        self._syncing = True
        for it in self._items.values():
            it.setSelected(it.node_id in ids)
        self._syncing = False

    def selected_node_ids(self) -> List[str]:
        return [it.node_id for it in self.selectedItems() if isinstance(it, NodeGraphicsItem)]
