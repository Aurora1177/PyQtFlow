"""Property editor for the selected document node."""

from __future__ import annotations

import json
from typing import Callable, Optional

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QWidget,
)

from .document.schema import Node


class PropertyPanel(QWidget):
    def __init__(self, on_changed: Optional[Callable[[], None]] = None, parent=None):
        super().__init__(parent)
        self._on_changed = on_changed
        self._blocked = False

        form = QFormLayout(self)
        self.edit_tag = QLineEdit()
        self.edit_tip = QLineEdit()
        self.sp_x = QDoubleSpinBox()
        self.sp_y = QDoubleSpinBox()
        self.sp_w = QDoubleSpinBox()
        self.sp_h = QDoubleSpinBox()
        for sp in (self.sp_x, self.sp_y):
            sp.setDecimals(0)
            sp.setRange(-100000, 100000)
        for sp in (self.sp_w, self.sp_h):
            sp.setDecimals(0)
            sp.setRange(1, 100000)
        self.combo_type = QComboBox()
        for zh, val in [
            ("容器 (frame)", "frame"),
            ("标签 (label)", "label"),
            ("按钮 (button)", "button"),
            ("下拉框 (combo)", "combo"),
            ("滚动区 (scroll)", "scroll"),
            ("表格 (table)", "table"),
        ]:
            self.combo_type.addItem(zh, val)
        self.combo_layout = QComboBox()
        for zh, val in [
            ("绝对坐标 (none)", "none"),
            ("纵向 (VBox)", "vbox"),
            ("横向 (HBox)", "hbox"),
        ]:
            self.combo_layout.addItem(zh, val)
        self.edit_text = QLineEdit()
        self.edit_page_id = QLineEdit()
        self.edit_display_ref = QLineEdit()

        self.edit_bg = QLineEdit()
        self.edit_border = QLineEdit()
        self.sp_bw = QSpinBox()
        self.sp_bw.setRange(0, 64)
        self.sp_radius = QSpinBox()
        self.sp_radius.setRange(0, 999)
        self.edit_text_color = QLineEdit()
        self.sp_font = QSpinBox()
        self.sp_font.setRange(6, 96)
        self.edit_font_weight = QLineEdit()
        self.edit_qss_extra = QPlainTextEdit()
        self.edit_qss_extra.setFixedHeight(72)
        self.chk_shadow = QCheckBox("投影效果（容器）")
        self.edit_user_data = QPlainTextEdit()
        self.edit_user_data.setPlaceholderText(
            '{"layout_stretch":1,"table_headers":[],"table_rows":[[]]}'
        )
        self.edit_user_data.setFixedHeight(80)

        form.addRow("标识 (tag)", self.edit_tag)
        form.addRow("提示 (tooltip)", self.edit_tip)
        form.addRow("X", self.sp_x)
        form.addRow("Y", self.sp_y)
        form.addRow("宽度", self.sp_w)
        form.addRow("高度", self.sp_h)
        form.addRow("类型", self.combo_type)
        form.addRow("布局", self.combo_layout)
        form.addRow("文本", self.edit_text)
        form.addRow("page_id", self.edit_page_id)
        form.addRow("display_ref", self.edit_display_ref)
        form.addRow("背景色", self.edit_bg)
        form.addRow("边框色", self.edit_border)
        form.addRow("边框宽度", self.sp_bw)
        form.addRow("圆角", self.sp_radius)
        form.addRow("文字颜色", self.edit_text_color)
        form.addRow("字号", self.sp_font)
        form.addRow("字重", self.edit_font_weight)
        form.addRow("附加 QSS", self.edit_qss_extra)
        form.addRow(self.chk_shadow)
        form.addRow("user_data (JSON)", self.edit_user_data)

        self.edit_tag.editingFinished.connect(self._fire)
        self.edit_tip.editingFinished.connect(self._fire)
        for sp in (self.sp_x, self.sp_y, self.sp_w, self.sp_h):
            sp.valueChanged.connect(self._fire)
        self.combo_type.currentIndexChanged.connect(self._fire)
        self.combo_layout.currentIndexChanged.connect(self._fire)
        self.edit_text.editingFinished.connect(self._fire)
        self.edit_page_id.editingFinished.connect(self._fire)
        self.edit_display_ref.editingFinished.connect(self._fire)
        self.edit_bg.editingFinished.connect(self._fire)
        self.edit_border.editingFinished.connect(self._fire)
        self.sp_bw.valueChanged.connect(self._fire)
        self.sp_radius.valueChanged.connect(self._fire)
        self.edit_text_color.editingFinished.connect(self._fire)
        self.sp_font.valueChanged.connect(self._fire)
        self.edit_font_weight.editingFinished.connect(self._fire)
        self.edit_qss_extra.textChanged.connect(self._fire)
        self.chk_shadow.stateChanged.connect(self._fire)
        self.edit_user_data.textChanged.connect(self._fire)

    def _fire(self) -> None:
        if self._blocked or not self._on_changed:
            return
        self._on_changed()

    def load_from_node(self, node: Optional[Node]) -> None:
        self._blocked = True
        if node is None:
            self.setEnabled(False)
            self._blocked = False
            return
        self.setEnabled(True)
        self.edit_tag.setText(node.tag)
        self.edit_tip.setText(node.tool_tip)
        self.sp_x.setValue(float(node.x))
        self.sp_y.setValue(float(node.y))
        self.sp_w.setValue(float(node.w))
        self.sp_h.setValue(float(node.h))
        idx = self.combo_type.findData(node.type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        idx2 = self.combo_layout.findData(node.layout_mode)
        if idx2 >= 0:
            self.combo_layout.setCurrentIndex(idx2)
        self.edit_text.setText(node.text)
        self.edit_page_id.setText(node.page_id)
        self.edit_display_ref.setText(node.display_ref)
        st = node.style
        self.edit_bg.setText(st.background_color)
        self.edit_border.setText(st.border_color)
        self.sp_bw.setValue(int(st.border_width))
        self.sp_radius.setValue(int(st.border_radius))
        self.edit_text_color.setText(st.text_color)
        self.sp_font.setValue(int(st.font_size))
        self.edit_font_weight.setText(st.font_weight)
        self.edit_qss_extra.setPlainText(st.qss_extra)
        self.chk_shadow.setChecked(bool(st.shadow_enabled))
        try:
            self.edit_user_data.setPlainText(
                json.dumps(node.user_data, indent=2, ensure_ascii=False) if node.user_data else "{}"
            )
        except (TypeError, ValueError):
            self.edit_user_data.setPlainText("{}")
        self._blocked = False

    def apply_to_node(self, node: Node) -> None:
        node.tag = self.edit_tag.text().strip() or node.tag
        node.tool_tip = self.edit_tip.text()
        node.x = float(self.sp_x.value())
        node.y = float(self.sp_y.value())
        node.w = float(self.sp_w.value())
        node.h = float(self.sp_h.value())
        t = self.combo_type.currentData()
        if isinstance(t, str):
            node.type = t
        lm = self.combo_layout.currentData()
        if isinstance(lm, str):
            node.layout_mode = lm
        node.text = self.edit_text.text()
        node.page_id = self.edit_page_id.text().strip()
        node.display_ref = self.edit_display_ref.text().strip()
        st = node.style
        st.background_color = self.edit_bg.text().strip() or st.background_color
        st.border_color = self.edit_border.text().strip() or st.border_color
        st.border_width = int(self.sp_bw.value())
        st.border_radius = int(self.sp_radius.value())
        st.text_color = self.edit_text_color.text().strip() or st.text_color
        st.font_size = int(self.sp_font.value())
        st.font_weight = self.edit_font_weight.text().strip() or "normal"
        st.qss_extra = self.edit_qss_extra.toPlainText().strip()
        st.shadow_enabled = self.chk_shadow.isChecked()
        raw = self.edit_user_data.toPlainText().strip()
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    node.user_data = dict(parsed)
            except json.JSONDecodeError:
                print("[PropertyPanel] user_data JSON 无效，保留原值")
