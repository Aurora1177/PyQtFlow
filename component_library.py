"""Left sidebar: icon-only component list with drag (QC-themed previews, no text on icons)."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QMimeData, QSize, Qt
from PyQt6.QtGui import QDrag, QIcon
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QWidget,
)

from .canvas.designer_view import MIME_QT_UI_BUILDER
from .component_icons import pixmap_for_kind
from .library.loader import list_presets


def _primitive_payload(ntype: str, tag: str) -> Dict[str, Any]:
    return {"k": "primitive", "t": ntype, "tag": tag}


def _preset_payload(pfile: str, kind: str) -> Dict[str, Any]:
    return {"k": "preset", "f": pfile, "kind": kind}


# Preset id -> icon painter key (graphical prototype, no text on icon)
PRESET_ICON_KEY: Dict[str, str] = {
    "custom_title_bar": "title_bar",
    "login_card": "login_card",
    "category_card": "category_card",
    "styled_combo": "combo",
    "inspection_upload_report": "report_full",
}


class ComponentLibraryWidget(QListWidget):
    """Icon grid; tooltips in Chinese only (icons have no visible text)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setViewMode(QListWidget.ViewMode.IconMode)
        self.setFlow(QListWidget.Flow.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setMovement(QListWidget.Movement.Static)
        self.setSpacing(10)
        self.setIconSize(QSize(56, 56))
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        self._populate()

    def _add_item(self, icon_key: str, tooltip_zh: str, payload: Dict[str, Any]) -> None:
        it = QListWidgetItem()
        it.setIcon(QIcon(pixmap_for_kind(icon_key)))
        it.setText("")
        it.setToolTip(tooltip_zh)
        it.setData(Qt.ItemDataRole.UserRole, payload)
        self.addItem(it)

    def _populate(self) -> None:
        primitives: List[tuple[str, str, str, str]] = [
            ("frame", "容器", "frame", "frame"),
            ("label", "文本标签", "label", "label"),
            ("button", "主按钮", "button", "button"),
            ("combo", "下拉框", "combo", "combo"),
            ("scroll", "滚动区域", "scroll", "scrollArea"),
            ("table", "表格", "table", "tableWidget"),
        ]
        for icon_key, tip, ntype, tag in primitives:
            self._add_item(icon_key, tip, _primitive_payload(ntype, tag))

        for preset in list_presets():
            pfile = preset.get("file", "")
            if not pfile:
                continue
            pid = preset.get("id", "")
            kind = preset.get("kind", "subtree")
            title_zh = preset.get("title_zh") or preset.get("title", pid)
            icon_key = PRESET_ICON_KEY.get(pid, "frame")
            self._add_item(icon_key, title_zh, _preset_payload(pfile, kind))

    def startDrag(self, supportedActions) -> None:
        item = self.currentItem()
        if item is None:
            return
        payload = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(payload, dict):
            return
        mime = QMimeData()
        mime.setData(MIME_QT_UI_BUILDER, json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        pix = item.icon().pixmap(self.iconSize())
        if not pix.isNull():
            drag.setPixmap(pix)
            drag.setHotSpot(pix.rect().center())
        drag.exec(Qt.DropAction.CopyAction)
