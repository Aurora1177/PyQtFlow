"""Graphics items for the designer canvas (selection, move, corner resize)."""

from __future__ import annotations

from enum import IntEnum
from typing import Callable, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QCursor, QPen
from PyQt6.QtWidgets import QGraphicsEllipseItem, QGraphicsRectItem, QGraphicsItem


class HandlePos(IntEnum):
    NONE = 0
    LEFT = 1
    RIGHT = 2
    TOP = 3
    BOTTOM = 4
    TOP_LEFT = 5
    TOP_RIGHT = 6
    BOTTOM_LEFT = 7
    BOTTOM_RIGHT = 8


_HANDLE_SIZE = 8.0
_HANDLE_OFFSET = _HANDLE_SIZE / 2


class ResizeHandleItem(QGraphicsEllipseItem):
    def __init__(self, pos: HandlePos, owner: "NodeGraphicsItem"):
        super().__init__(-_HANDLE_OFFSET, -_HANDLE_OFFSET, _HANDLE_SIZE, _HANDLE_SIZE)
        self._pos = pos
        self._owner = owner
        self.setBrush(QBrush(QColor("#4482FF")))
        self.setPen(QPen(QColor("#ffffff"), 1))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setAcceptHoverEvents(True)
        self.setCursor(self._cursor_for(pos))
        self._drag_start_scene: Optional[QPointF] = None
        self._rect_start: Optional[QRectF] = None

    def _cursor_for(self, pos: HandlePos) -> Qt.CursorShape:
        m = {
            HandlePos.LEFT: Qt.CursorShape.SizeHorCursor,
            HandlePos.RIGHT: Qt.CursorShape.SizeHorCursor,
            HandlePos.TOP: Qt.CursorShape.SizeVerCursor,
            HandlePos.BOTTOM: Qt.CursorShape.SizeVerCursor,
            HandlePos.TOP_LEFT: Qt.CursorShape.SizeFDiagCursor,
            HandlePos.TOP_RIGHT: Qt.CursorShape.SizeBDiagCursor,
            HandlePos.BOTTOM_LEFT: Qt.CursorShape.SizeBDiagCursor,
            HandlePos.BOTTOM_RIGHT: Qt.CursorShape.SizeFDiagCursor,
        }
        return m.get(pos, Qt.CursorShape.ArrowCursor)

    def place_on_owner_rect(self, r: QRectF) -> None:
        x0, y0, x1, y1 = r.left(), r.top(), r.right(), r.bottom()
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        pts = {
            HandlePos.LEFT: (x0, cy),
            HandlePos.RIGHT: (x1, cy),
            HandlePos.TOP: (cx, y0),
            HandlePos.BOTTOM: (cx, y1),
            HandlePos.TOP_LEFT: (x0, y0),
            HandlePos.TOP_RIGHT: (x1, y0),
            HandlePos.BOTTOM_LEFT: (x0, y1),
            HandlePos.BOTTOM_RIGHT: (x1, y1),
        }
        px, py = pts[self._pos]
        self.setPos(px, py)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_scene = event.scenePos()
            r = self._owner.rect()
            sp = self._owner.scenePos()
            self._rect_start = QRectF(sp.x(), sp.y(), r.width(), r.height())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_start_scene is not None and self._rect_start is not None:
            delta = event.scenePos() - self._drag_start_scene
            self._owner.apply_handle_drag(self._pos, delta, self._rect_start)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_scene = None
            self._rect_start = None
            self._owner.commit_geometry()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class NodeGraphicsItem(QGraphicsRectItem):
    """One document node on the canvas (absolute scene coordinates)."""

    def __init__(
        self,
        node_id: str,
        rect: QRectF,
        *,
        is_root: bool = False,
        on_geometry_committed: Optional[Callable[["NodeGraphicsItem"], None]] = None,
    ):
        super().__init__(rect)
        self.node_id = node_id
        self.is_root = is_root
        self._on_geometry_committed = on_geometry_committed
        self._handles: list[ResizeHandleItem] = []
        self._suppress_commit = False
        self._min_size = 20.0

        flags = (
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        if not is_root:
            flags |= QGraphicsItem.GraphicsItemFlag.ItemIsMovable
        self.setFlags(flags)
        self.setAcceptHoverEvents(True)
        self._update_look()

        if not is_root:
            for hp in (
                HandlePos.LEFT,
                HandlePos.RIGHT,
                HandlePos.TOP,
                HandlePos.BOTTOM,
                HandlePos.TOP_LEFT,
                HandlePos.TOP_RIGHT,
                HandlePos.BOTTOM_LEFT,
                HandlePos.BOTTOM_RIGHT,
            ):
                h = ResizeHandleItem(hp, self)
                h.setParentItem(self)
                h.setZValue(10)
                h.setVisible(False)
                self._handles.append(h)
            self._layout_handles()

    def _update_look(self) -> None:
        if self.is_root:
            pen = QPen(QColor("#888888"), 2, Qt.PenStyle.DashLine)
            self.setPen(pen)
            self.setBrush(QBrush(QColor(240, 242, 245, 200)))
        else:
            self.setPen(QPen(QColor("#4482FF") if self.isSelected() else QColor("#d9d9d9"), 1))
            self.setBrush(QBrush(QColor(255, 255, 255, 80)))

    def itemChange(self, change, value):
        res = super().itemChange(change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemSelectedChange:
            for h in self._handles:
                h.setVisible(bool(value) and not self.is_root)
            if not self.is_root:
                self._layout_handles()
            self._update_look()
        if change == QGraphicsItem.GraphicsItemChange.ItemSelectedHasChanged:
            self._update_look()
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and not self.is_root:
            if not self._suppress_commit:
                self.commit_geometry()
        return res

    def _layout_handles(self) -> None:
        r = self.rect()
        for h in self._handles:
            h.place_on_owner_rect(r)

    def apply_handle_drag(self, pos: HandlePos, delta: QPointF, start: QRectF) -> None:
        l, t, rr, b = start.left(), start.top(), start.right(), start.bottom()
        dl, dt, dr, db = 0.0, 0.0, 0.0, 0.0
        dx, dy = delta.x(), delta.y()

        if pos in (HandlePos.LEFT, HandlePos.TOP_LEFT, HandlePos.BOTTOM_LEFT):
            dl = dx
        if pos in (HandlePos.RIGHT, HandlePos.TOP_RIGHT, HandlePos.BOTTOM_RIGHT):
            dr = dx
        if pos in (HandlePos.TOP, HandlePos.TOP_LEFT, HandlePos.TOP_RIGHT):
            dt = dy
        if pos in (HandlePos.BOTTOM, HandlePos.BOTTOM_LEFT, HandlePos.BOTTOM_RIGHT):
            db = dy

        nl = l + dl
        nt = t + dt
        nr = rr + dr
        nb = b + db

        if nr - nl < self._min_size:
            if pos in (HandlePos.LEFT, HandlePos.TOP_LEFT, HandlePos.BOTTOM_LEFT):
                nl = nr - self._min_size
            else:
                nr = nl + self._min_size
        if nb - nt < self._min_size:
            if pos in (HandlePos.TOP, HandlePos.TOP_LEFT, HandlePos.TOP_RIGHT):
                nt = nb - self._min_size
            else:
                nb = nt + self._min_size

        new_rect = QRectF(QPointF(nl, nt), QPointF(nr, nb)).normalized()
        self._suppress_commit = True
        self.setRect(QRectF(0, 0, new_rect.width(), new_rect.height()))
        self.setPos(new_rect.topLeft())
        self._suppress_commit = False
        self._layout_handles()
        self._update_look()

    def commit_geometry(self) -> None:
        if self._on_geometry_committed:
            self._on_geometry_committed(self)

    def refresh_from_node(self, node, abs_x: float, abs_y: float) -> None:
        """Update rect and position from document (absolute scene position)."""
        self._suppress_commit = True
        self.setRect(0, 0, max(node.w, 1), max(node.h, 1))
        self.setPos(abs_x, abs_y)
        self._suppress_commit = False
        self._layout_handles()
        self._update_look()

    def paint(self, painter, option, widget=None):
        super().paint(painter, option, widget)
