"""QGraphicsView with drop support for the component library (canvas interaction entry point)."""

from __future__ import annotations

import json
from typing import Any, Callable, Dict

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PyQt6.QtWidgets import QGraphicsView

MIME_QT_UI_BUILDER = "application/x-qt-ui-builder"


class DesignerGraphicsView(QGraphicsView):
    """
    Canvas view: renders QGraphicsScene items (see scene.py / items.py).
    Drop events are forwarded to the main window with scene coordinates.
    """

    def __init__(
        self,
        scene,
        on_drop: Callable[[Dict[str, Any], "QPointF"], None],
        parent=None,
    ):
        super().__init__(scene, parent)
        self._on_drop = on_drop
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasFormat(MIME_QT_UI_BUILDER):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if event.mimeData().hasFormat(MIME_QT_UI_BUILDER):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if event.mimeData().hasFormat(MIME_QT_UI_BUILDER):
            raw = bytes(event.mimeData().data(MIME_QT_UI_BUILDER)).decode("utf-8")
            payload = json.loads(raw)
            pos = self.mapToScene(event.position().toPoint())
            self._on_drop(payload, pos)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)
