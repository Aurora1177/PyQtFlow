"""Qt Visual Builder main window: tree, canvas, properties, file and library menus."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QAction, QKeySequence, QPainter
from PyQt6.QtWidgets import (
    QFileDialog,
    QGraphicsView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .canvas.designer_view import DesignerGraphicsView
from .canvas.items import NodeGraphicsItem
from .canvas.scene import DesignerScene, find_node_with_parent
from .codegen.emit_pyqt import emit_pyqt_module
from .component_library import ComponentLibraryWidget
from .document.io import load_document, save_document
from .document.schema import Node, new_empty_document
from .library.loader import list_presets, load_preset, load_preset_document
from .property_panel import PropertyPanel


def _remove_node(root: Node, node_id: str) -> bool:
    for i, c in enumerate(root.children):
        if c.id == node_id:
            root.children.pop(i)
            return True
        if _remove_node(c, node_id):
            return True
    return False


def _make_node(
    ntype: str,
    tag: str,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    layout_mode: str = "none",
    user_data: Optional[Dict[str, Any]] = None,
) -> Node:
    return Node(
        id=Node.new_id(),
        type=ntype,
        tag=tag,
        x=x,
        y=y,
        w=w,
        h=h,
        text=text,
        layout_mode=layout_mode,
        user_data=dict(user_data or {}),
        children=[],
    )


class DesignerMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Qt 界面搭建器")
        self.resize(1400, 820)

        self._doc_path: Optional[Path] = None
        self._doc = new_empty_document()
        self._tree_item_by_id: Dict[str, QTreeWidgetItem] = {}

        self._scene = DesignerScene(on_structure_changed=self._on_scene_doc_changed)
        self._scene.set_document(self._doc)
        self._scene.selectionChanged.connect(self._on_scene_selection_changed)

        self._view = DesignerGraphicsView(self._scene, self._handle_canvas_drop, self)
        self._view.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self._view.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )

        self._library = ComponentLibraryWidget()
        self._library.setMinimumWidth(200)
        self._library.setMaximumWidth(280)

        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["节点", "类型"])
        self._tree.itemSelectionChanged.connect(self._on_tree_selection_changed)

        self._props = PropertyPanel(on_changed=self._on_property_changed)

        self._build_menu()
        self._build_toolbar()
        self._build_central()

        self._rebuild_tree()
        self._select_single(self._doc.root.id)

    def _build_menu(self) -> None:
        bar = self.menuBar()
        file_m = bar.addMenu("文件")
        act_new = QAction("新建", self)
        act_new.setShortcut(QKeySequence.StandardKey.New)
        act_new.triggered.connect(self._action_new)
        file_m.addAction(act_new)
        act_open = QAction("打开…", self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self._action_open)
        file_m.addAction(act_open)
        act_save = QAction("保存", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self._action_save)
        file_m.addAction(act_save)
        act_save_as = QAction("另存为…", self)
        act_save_as.triggered.connect(self._action_save_as)
        file_m.addAction(act_save_as)
        file_m.addSeparator()
        act_export = QAction("导出 Python…", self)
        act_export.triggered.connect(self._action_export_py)
        file_m.addAction(act_export)

        lib_m = bar.addMenu("预设库")
        for preset in list_presets():
            title = preset.get("title_zh") or preset.get("title", preset.get("id", "Preset"))
            act = QAction(title, self)
            pfile = preset.get("file", "")
            kind = preset.get("kind", "subtree")
            act.triggered.connect(
                lambda checked=False, pf=pfile, k=kind: self._apply_preset(pf, k)
            )
            lib_m.addAction(act)

        help_m = bar.addMenu("帮助")
        act_about = QAction("关于", self)
        act_about.triggered.connect(self._action_about)
        help_m.addAction(act_about)

    def _build_toolbar(self) -> None:
        tb = QToolBar()
        tb.setMovable(False)
        self.addToolBar(tb)
        for label, slot in (
            ("添加容器", lambda: self._add_primitive("frame", "frame")),
            ("添加标签", lambda: self._add_primitive("label", "Label")),
            ("添加按钮", lambda: self._add_primitive("button", "Button")),
            ("添加下拉框", lambda: self._add_primitive("combo", "combo")),
            ("添加滚动区", lambda: self._add_primitive("scroll", "scrollArea")),
            ("添加表格", lambda: self._add_primitive("table", "tableWidget")),
            ("删除", self._action_delete_selected),
        ):
            a = QAction(label, self)
            a.triggered.connect(slot)
            tb.addAction(a)

        del_short = QAction(self)
        del_short.setShortcut(QKeySequence(Qt.Key.Key_Delete))
        del_short.triggered.connect(self._action_delete_selected)
        self.addAction(del_short)

    def _build_central(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.addWidget(QLabel("组件库（拖拽图标到画布）"))
        lv.addWidget(self._library, 2)
        lv.addWidget(QLabel("文档树"))
        lv.addWidget(self._tree, 1)
        splitter.addWidget(left)
        splitter.addWidget(self._view)
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.addWidget(QLabel("属性"))
        rv.addWidget(self._props)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 1)
        cw = QWidget()
        ch = QHBoxLayout(cw)
        ch.addWidget(splitter)
        self.setCentralWidget(cw)

    def _action_about(self) -> None:
        QMessageBox.information(
            self,
            "Qt 界面搭建器",
            "画布渲染与节点同步代码：\n"
            "  src/qt_ui_builder/canvas/scene.py — QGraphicsScene 与文档树同步\n"
            "  src/qt_ui_builder/canvas/items.py — 画布上的矩形与缩放手柄\n"
            "  src/qt_ui_builder/canvas/designer_view.py — 画布视图与拖放\n\n"
            "从仓库根目录运行：python main_designer.py\n"
            "保存 JSON，从「文件」菜单导出单个 .py 模块。",
        )

    def _handle_canvas_drop(self, payload: Dict[str, Any], scene_pos: QPointF) -> None:
        if payload.get("k") == "preset" and payload.get("kind") == "document":
            self._apply_preset(str(payload.get("f", "")), "document")
            return
        parent, rx, ry = self._parent_and_rel_pos(scene_pos)
        if payload.get("k") == "primitive":
            self._add_primitive_at(
                str(payload.get("t", "frame")),
                str(payload.get("tag", "node")),
                rx,
                ry,
                parent,
            )
        elif payload.get("k") == "preset":
            self._apply_preset_at_drop(
                str(payload.get("f", "")),
                str(payload.get("kind", "subtree")),
                rx,
                ry,
                parent,
            )

    def _parent_and_rel_pos(self, scene_pos: QPointF):
        items = self._scene.items(scene_pos)
        for it in items:
            if isinstance(it, NodeGraphicsItem) and not it.is_root:
                nid = it.node_id
                node, _ = find_node_with_parent(self._doc.root, nid)
                if node and node.type == "frame":
                    sp = it.scenePos()
                    return node, scene_pos.x() - sp.x(), scene_pos.y() - sp.y()
        return self._doc.root, scene_pos.x(), scene_pos.y()

    def _add_primitive_at(
        self,
        ntype: str,
        default_tag: str,
        rel_x: float,
        rel_y: float,
        parent: Node,
    ) -> None:
        w, h = 160, 40
        lm = "none"
        ud: Optional[Dict[str, Any]] = None
        if ntype == "scroll":
            w, h = 400, 320
            lm = "vbox"
        elif ntype == "table":
            w, h = 400, 200
            ud = {
                "table_headers": ["A", "B"],
                "table_rows": [["1", "2"], ["3", "4"]],
            }
        text = "Text" if ntype in ("label", "button") else ""
        child = _make_node(
            ntype,
            default_tag,
            rel_x,
            rel_y,
            w,
            h,
            text=text,
            layout_mode=lm,
            user_data=ud,
        )
        parent.children.append(child)
        self._scene.rebuild_from_document()
        self._rebuild_tree()
        self._select_single(child.id)

    def _apply_preset_at_drop(
        self,
        rel_file: str,
        kind: str,
        rel_x: float,
        rel_y: float,
        parent: Node,
    ) -> None:
        if not rel_file:
            return
        try:
            subtree = load_preset(rel_file)
            subtree.x = rel_x
            subtree.y = rel_y
            parent.children.append(subtree)
            self._scene.rebuild_from_document()
            self._rebuild_tree()
            self._select_single(subtree.id)
        except Exception as e:
            QMessageBox.warning(self, "预设", str(e))

    def _on_scene_doc_changed(self) -> None:
        self._rebuild_tree()
        self._refresh_props_for_selection()

    def _on_scene_selection_changed(self) -> None:
        ids = self._scene.selected_node_ids()
        if len(ids) == 1:
            self._select_tree_id(ids[0], sync_scene=False)
            self._refresh_props_for_selection()
        elif not ids:
            self._props.load_from_node(None)

    def _on_tree_selection_changed(self) -> None:
        items = self._tree.selectedItems()
        if len(items) != 1:
            return
        nid = items[0].data(0, Qt.ItemDataRole.UserRole)
        if isinstance(nid, str):
            self._scene.select_node_ids([nid])
            self._refresh_props_for_selection()

    def _select_tree_id(self, node_id: str, sync_scene: bool = True) -> None:
        item = self._tree_item_by_id.get(node_id)
        self._tree.blockSignals(True)
        self._tree.clearSelection()
        if item:
            item.setSelected(True)
            self._tree.scrollToItem(item)
        self._tree.blockSignals(False)
        if sync_scene:
            self._scene.select_node_ids([node_id])

    def _select_single(self, node_id: str) -> None:
        self._select_tree_id(node_id, sync_scene=True)

    def _current_node_id(self) -> Optional[str]:
        items = self._tree.selectedItems()
        if len(items) != 1:
            return None
        nid = items[0].data(0, Qt.ItemDataRole.UserRole)
        return nid if isinstance(nid, str) else None

    def _refresh_props_for_selection(self) -> None:
        nid = self._current_node_id()
        if not nid:
            self._props.load_from_node(None)
            return
        node, _ = find_node_with_parent(self._doc.root, nid)
        self._props.load_from_node(node)

    def _on_property_changed(self) -> None:
        nid = self._current_node_id()
        if not nid:
            return
        node, _ = find_node_with_parent(self._doc.root, nid)
        if node is None:
            return
        try:
            self._props.apply_to_node(node)
            node.validate()
        except ValueError as e:
            print(f"[Designer] validation: {e}")
            return
        self._scene.refresh_node_item(nid)
        self._rebuild_tree()
        self._select_single(nid)

    def _rebuild_tree(self) -> None:
        self._tree.clear()
        self._tree_item_by_id.clear()

        def visit(n: Node, parent_item: Optional[QTreeWidgetItem]) -> None:
            item = QTreeWidgetItem([f"{n.tag}", n.type])
            item.setData(0, Qt.ItemDataRole.UserRole, n.id)
            self._tree_item_by_id[n.id] = item
            if parent_item is None:
                self._tree.addTopLevelItem(item)
            else:
                parent_item.addChild(item)
            for c in n.children:
                visit(c, item)

        visit(self._doc.root, None)
        self._tree.expandAll()

    def _insert_parent_for_add(self) -> Node:
        nid = self._current_node_id()
        if not nid:
            return self._doc.root
        node, parent = find_node_with_parent(self._doc.root, nid)
        if node is None:
            return self._doc.root
        if node.type == "frame":
            return node
        return parent or self._doc.root

    def _add_primitive(self, ntype: str, default_tag: str) -> None:
        parent = self._insert_parent_for_add()
        self._add_primitive_at(ntype, default_tag, 24, 24, parent)

    def _apply_preset(self, rel_file: str, kind: str = "subtree") -> None:
        if not rel_file:
            return
        try:
            if kind == "document":
                self._doc = load_preset_document(rel_file)
                self._doc_path = None
                self._scene.set_document(self._doc)
                self._rebuild_tree()
                self._select_single(self._doc.root.id)
            else:
                subtree = load_preset(rel_file)
                parent = self._insert_parent_for_add()
                parent.children.append(subtree)
                self._scene.rebuild_from_document()
                self._rebuild_tree()
                self._select_single(subtree.id)
        except Exception as e:
            QMessageBox.warning(self, "预设", str(e))

    def _action_delete_selected(self) -> None:
        nid = self._current_node_id()
        if not nid or nid == self._doc.root.id:
            return
        if not _remove_node(self._doc.root, nid):
            return
        self._scene.rebuild_from_document()
        self._rebuild_tree()
        self._select_single(self._doc.root.id)

    def _action_new(self) -> None:
        self._doc = new_empty_document()
        self._doc_path = None
        self._scene.set_document(self._doc)
        self._rebuild_tree()
        self._select_single(self._doc.root.id)

    def _action_open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "打开工程", "", "JSON (*.json)")
        if not path:
            return
        try:
            self._doc = load_document(path)
        except Exception as e:
            QMessageBox.warning(self, "打开", str(e))
            return
        self._doc_path = Path(path)
        self._scene.set_document(self._doc)
        self._rebuild_tree()
        self._select_single(self._doc.root.id)

    def _action_save(self) -> None:
        if self._doc_path is None:
            self._action_save_as()
            return
        try:
            save_document(self._doc, self._doc_path)
        except Exception as e:
            QMessageBox.warning(self, "保存", str(e))

    def _action_save_as(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "保存工程", "", "JSON (*.json)")
        if not path:
            return
        if not path.endswith(".json"):
            path += ".json"
        try:
            save_document(self._doc, path)
            self._doc_path = Path(path)
        except Exception as e:
            QMessageBox.warning(self, "另存为", str(e))

    def _action_export_py(self) -> None:
        name, ok = QInputDialog.getText(self, "导出", "生成的类名：", text="GeneratedView")
        if not ok or not name.strip():
            return
        class_name = name.strip()
        path, _ = QFileDialog.getSaveFileName(self, "导出 Python", "", "Python (*.py)")
        if not path:
            return
        if not path.endswith(".py"):
            path += ".py"
        try:
            self._doc.validate()
            src = emit_pyqt_module(self._doc, class_name=class_name)
            Path(path).write_text(src, encoding="utf-8")
            QMessageBox.information(self, "导出", f"已写入 {path}")
        except Exception as e:
            QMessageBox.warning(self, "导出", str(e))
