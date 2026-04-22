"""Emit a single runnable PyQt6 module from a Document."""

from __future__ import annotations

import json
import re
from typing import List, Tuple

from ..document.schema import Document, Node


def _safe_py_name(tag: str, fallback: str) -> str:
    s = re.sub(r"[^0-9a-zA-Z_]", "_", tag.strip() or fallback)
    if s and s[0].isdigit():
        s = "_" + s
    return s or fallback


def _style_to_qss_fragment(node: Node, selector_base: str) -> str:
    st = node.style
    parts: List[str] = []
    if st.background_color:
        parts.append(f"background-color: {st.background_color};")
    if st.border_width > 0:
        parts.append(f"border: {st.border_width}px solid {st.border_color};")
    else:
        parts.append("border: none;")
    if st.border_radius:
        parts.append(f"border-radius: {st.border_radius}px;")
    if node.type in ("label", "button", "combo", "table"):
        parts.append(f"color: {st.text_color};")
        parts.append(f"font-size: {st.font_size}px;")
        if st.font_weight and st.font_weight != "normal":
            parts.append(f"font-weight: {st.font_weight};")
    block = f"{selector_base} {{ {' '.join(parts)} }}"
    extra = (st.qss_extra or "").strip()
    if extra:
        return block + "\n" + extra
    return block


def _layout_margins(node: Node) -> Tuple[int, int, int, int]:
    m = node.user_data.get("layout_margins")
    if isinstance(m, (list, tuple)) and len(m) >= 4:
        return int(m[0]), int(m[1]), int(m[2]), int(m[3])
    return 0, 0, 0, 0


def _emit_shadow_effect(var: str, node: Node, lines: List[str], indent: str) -> None:
    if node.type != "frame":
        return
    if not (node.style.shadow_enabled or node.user_data.get("shadow_effect")):
        return
    blur = int(node.user_data.get("shadow_blur", 40))
    dx = int(node.user_data.get("shadow_dx", 0))
    dy = int(node.user_data.get("shadow_dy", 12))
    alpha = int(node.user_data.get("shadow_alpha", 28))
    lines.append(f"{indent}__sh_{var} = QGraphicsDropShadowEffect(self)")
    lines.append(f"{indent}__sh_{var}.setBlurRadius({blur})")
    lines.append(f"{indent}__sh_{var}.setOffset({dx}, {dy})")
    lines.append(f"{indent}__sh_{var}.setColor(QColor(0, 0, 0, {alpha}))")
    lines.append(f"{indent}self.{var}.setGraphicsEffect(__sh_{var})")


def _emit_node(
    node: Node,
    parent_py: str,
    lines: List[str],
    indent: str,
    in_layout: bool = False,
) -> str:
    """Create widget for node under parent_py; return Python attr name."""
    var = _safe_py_name(node.tag, f"w_{node.id[:8].replace('-', '_')}")
    tag_q = node.tag.replace("\\", "\\\\").replace('"', '\\"')

    def _geom_or_min() -> None:
        if in_layout:
            lines.append(f"{indent}self.{var}.setMinimumSize(int({node.w}), int({node.h}))")
        else:
            lines.append(
                f"{indent}self.{var}.setGeometry(int({node.x}), int({node.y}), int({node.w}), int({node.h}))"
            )

    if node.type == "frame":
        lines.append(f"{indent}self.{var} = QFrame({parent_py})")
        lines.append(f'{indent}self.{var}.setObjectName("{tag_q}")')
        _geom_or_min()
        lines.append(
            f"{indent}self.{var}.setStyleSheet({_style_to_qss_fragment(node, 'QFrame#' + tag_q)!r})"
        )
        if node.tool_tip:
            lines.append(f"{indent}self.{var}.setToolTip({node.tool_tip!r})")
        _emit_shadow_effect(var, node, lines, indent)

        lm = node.layout_mode or "none"
        if lm == "none":
            for ch in node.children:
                _emit_node(ch, f"self.{var}", lines, indent, in_layout=False)
        else:
            lo = "QVBoxLayout()" if lm == "vbox" else "QHBoxLayout()"
            lines.append(f"{indent}__lo_{var} = {lo}")
            mg = _layout_margins(node)
            lines.append(
                f"{indent}__lo_{var}.setContentsMargins({mg[0]}, {mg[1]}, {mg[2]}, {mg[3]})"
            )
            sp = int(node.user_data.get("layout_spacing", 8))
            lines.append(f"{indent}__lo_{var}.setSpacing({sp})")
            lines.append(f"{indent}self.{var}.setLayout(__lo_{var})")
            if lm == "hbox" and node.user_data.get("hbox_stretch_start"):
                lines.append(f"{indent}__lo_{var}.addStretch()")
            for ch in node.children:
                cv = _emit_node(ch, f"self.{var}", lines, indent, in_layout=True)
                stf = int(ch.user_data.get("layout_stretch", 0))
                if stf > 0:
                    lines.append(f"{indent}__lo_{var}.addWidget(self.{cv}, {stf})")
                else:
                    lines.append(f"{indent}__lo_{var}.addWidget(self.{cv})")
            if lm == "hbox" and node.user_data.get("hbox_stretch_end"):
                lines.append(f"{indent}__lo_{var}.addStretch()")
        return var

    if node.type == "scroll":
        lines.append(f"{indent}self.{var} = QScrollArea({parent_py})")
        lines.append(f'{indent}self.{var}.setObjectName("{tag_q}")')
        _geom_or_min()
        lines.append(f"{indent}self.{var}.setWidgetResizable(True)")
        lines.append(f"{indent}self.{var}.setFrameShape(QFrame.Shape.NoFrame)")
        lines.append(
            f"{indent}self.{var}.setStyleSheet({_style_to_qss_fragment(node, 'QScrollArea#' + tag_q)!r})"
        )
        inner = f"{var}_inner"
        lines.append(f"{indent}self.{inner} = QWidget()")
        mg = _layout_margins(node)
        lo = "QVBoxLayout()" if (node.layout_mode or "vbox") == "vbox" else "QHBoxLayout()"
        lines.append(f"{indent}__lo_{inner} = {lo}")
        lines.append(
            f"{indent}__lo_{inner}.setContentsMargins({mg[0]}, {mg[1]}, {mg[2]}, {mg[3]})"
        )
        sp = int(node.user_data.get("layout_spacing", 16))
        lines.append(f"{indent}__lo_{inner}.setSpacing({sp})")
        lines.append(f"{indent}self.{inner}.setLayout(__lo_{inner})")
        for ch in node.children:
            cv = _emit_node(ch, f"self.{inner}", lines, indent, in_layout=True)
            stf = int(ch.user_data.get("layout_stretch", 0))
            if stf > 0:
                lines.append(f"{indent}__lo_{inner}.addWidget(self.{cv}, {stf})")
            else:
                lines.append(f"{indent}__lo_{inner}.addWidget(self.{cv})")
        lines.append(f"{indent}self.{var}.setWidget(self.{inner})")
        return var

    if node.type == "table":
        headers = node.user_data.get("table_headers") or []
        rows = node.user_data.get("table_rows") or []
        if not isinstance(headers, list):
            headers = []
        if not isinstance(rows, list):
            rows = []
        nrows = len(rows)
        if headers:
            ncols = len(headers)
        else:
            ncols = max((len(r) for r in rows if isinstance(r, (list, tuple))), default=1)
        if ncols < 1:
            ncols = 1
        lines.append(f"{indent}self.{var} = QTableWidget({nrows}, {ncols}, {parent_py})")
        lines.append(f'{indent}self.{var}.setObjectName("{tag_q}")')
        _geom_or_min()
        if headers:
            hdr_repr = json.dumps([str(h) for h in headers], ensure_ascii=False)
            lines.append(f"{indent}self.{var}.setHorizontalHeaderLabels({hdr_repr})")
        lines.append(
            f"{indent}self.{var}.setStyleSheet({_style_to_qss_fragment(node, 'QTableWidget#' + tag_q)!r})"
        )
        lines.append(f"{indent}self.{var}.horizontalHeader().setStretchLastSection(True)")
        lines.append(f"{indent}self.{var}.setShowGrid(True)")
        lines.append(f"{indent}self.{var}.setAlternatingRowColors(False)")
        for ri, row in enumerate(rows):
            if not isinstance(row, (list, tuple)):
                continue
            for ci, cell in enumerate(row):
                if ci >= ncols:
                    break
                lines.append(
                    f"{indent}self.{var}.setItem({ri}, {ci}, QTableWidgetItem({str(cell)!r}))"
                )
        if node.tool_tip:
            lines.append(f"{indent}self.{var}.setToolTip({node.tool_tip!r})")
        return var

    if node.type == "label":
        lines.append(f"{indent}self.{var} = QLabel({node.text!r}, {parent_py})")
        lines.append(f'{indent}self.{var}.setObjectName("{tag_q}")')
        _geom_or_min()
        lines.append(
            f"{indent}self.{var}.setStyleSheet({_style_to_qss_fragment(node, 'QLabel#' + tag_q)!r})"
        )
        if node.tool_tip:
            lines.append(f"{indent}self.{var}.setToolTip({node.tool_tip!r})")
        return var

    if node.type == "button":
        lines.append(f"{indent}self.{var} = QPushButton({node.text!r}, {parent_py})")
        lines.append(f'{indent}self.{var}.setObjectName("{tag_q}")')
        _geom_or_min()
        lines.append(
            f"{indent}self.{var}.setStyleSheet({_style_to_qss_fragment(node, 'QPushButton#' + tag_q)!r})"
        )
        if node.tool_tip:
            lines.append(f"{indent}self.{var}.setToolTip({node.tool_tip!r})")
        return var

    if node.type == "combo":
        lines.append(f"{indent}self.{var} = QComboBox({parent_py})")
        lines.append(f'{indent}self.{var}.setObjectName("{tag_q}")')
        _geom_or_min()
        lines.append(
            f"{indent}self.{var}.setStyleSheet({_style_to_qss_fragment(node, 'QComboBox#' + tag_q)!r})"
        )
        if node.tool_tip:
            lines.append(f"{indent}self.{var}.setToolTip({node.tool_tip!r})")
        return var

    raise ValueError(f"Unknown node type: {node.type}")


def emit_pyqt_module(doc: Document, class_name: str = "GeneratedView") -> str:
    """Return full Python source for a QWidget subclass."""
    root = doc.root
    root_tag = root.tag.replace("\\", "\\\\").replace('"', '\\"')
    lines: List[str] = [
        '"""Auto-generated by qt_ui_builder — edit in designer and re-export."""',
        "from __future__ import annotations",
        "",
        "from PyQt6.QtGui import QColor",
        "from PyQt6.QtWidgets import (",
        "    QComboBox,",
        "    QFrame,",
        "    QGraphicsDropShadowEffect,",
        "    QHBoxLayout,",
        "    QLabel,",
        "    QPushButton,",
        "    QScrollArea,",
        "    QTableWidget,",
        "    QTableWidgetItem,",
        "    QVBoxLayout,",
        "    QWidget,",
        ")",
        "",
        "",
        f"class {class_name}(QWidget):",
        '    """Generated UI root."""',
        "",
        "    def __init__(self, parent=None):",
        "        super().__init__(parent)",
        f'        self.setObjectName("{root_tag}")',
        f"        self.resize(int({root.w}), int({root.h}))",
        "        self._setup_ui()",
        "",
        "    def _setup_ui(self) -> None:",
    ]
    indent = "        "
    body: List[str] = []
    rlm = root.layout_mode or "none"
    if rlm == "none":
        for ch in root.children:
            _emit_node(ch, "self", body, indent, in_layout=False)
    else:
        lo = "QVBoxLayout()" if rlm == "vbox" else "QHBoxLayout()"
        body.append(f"{indent}__root_lo = {lo}")
        mg = _layout_margins(doc.root)
        body.append(
            f"{indent}__root_lo.setContentsMargins({mg[0]}, {mg[1]}, {mg[2]}, {mg[3]})"
        )
        sp = int(doc.root.user_data.get("layout_spacing", 0))
        body.append(f"{indent}__root_lo.setSpacing({sp})")
        body.append(f"{indent}self.setLayout(__root_lo)")
        for ch in root.children:
            v = _emit_node(ch, "self", body, indent, in_layout=True)
            stf = int(ch.user_data.get("layout_stretch", 0))
            if stf > 0:
                body.append(f"{indent}__root_lo.addWidget(self.{v}, {stf})")
            else:
                body.append(f"{indent}__root_lo.addWidget(self.{v})")

    body.append(
        f"{indent}self.setStyleSheet({_style_to_qss_fragment(root, 'QWidget#' + root_tag)!r})"
    )
    lines.extend(body)
    lines.extend(
        [
            "",
            "",
            'if __name__ == "__main__":',
            "    import sys",
            "    from PyQt6.QtWidgets import QApplication",
            "",
            "    app = QApplication(sys.argv)",
            f"    w = {class_name}()",
            "    w.show()",
            "    sys.exit(app.exec())",
            "",
        ]
    )
    return "\n".join(lines)
