"""Graphical previews for the component library (QC-style, no text)."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap


def pixmap_for_kind(kind: str, size: int = 56) -> QPixmap:
    """Return a small pixmap icon for library display (no text)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = float(size)
    m = s * 0.12
    inner = QRectF(m, m, s - 2 * m, s - 2 * m)

    if kind == "frame":
        p.setPen(QPen(QColor("#d9d9d9"), 1))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(inner, 6, 6)

    elif kind == "label":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#f0f0f0"))
        p.drawRoundedRect(inner.adjusted(2, 8, -2, -8), 4, 4)

    elif kind == "button":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#4482FF"))
        p.drawRoundedRect(inner.adjusted(4, 10, -4, -10), 6, 6)

    elif kind == "combo":
        p.setPen(QPen(QColor("#d9d9d9"), 1))
        p.setBrush(QColor("#ffffff"))
        r = inner.adjusted(2, 8, -2, -8)
        p.drawRoundedRect(r, 5, 5)
        p.setPen(QPen(QColor("#888888"), 1))
        ax = r.right() - 10
        cy = r.center().y()
        p.drawLine(QPointF(ax, cy - 3), QPointF(ax - 5, cy))
        p.drawLine(QPointF(ax - 5, cy), QPointF(ax, cy + 3))

    elif kind == "scroll":
        p.setPen(QPen(QColor("#bfbfbf"), 1))
        p.setBrush(QColor("#fafafa"))
        p.drawRoundedRect(inner, 4, 4)
        p.setPen(QPen(QColor("#d9d9d9"), 1, Qt.PenStyle.DashLine))
        p.drawRoundedRect(inner.adjusted(6, 6, -10, -6), 3, 3)

    elif kind == "table":
        p.setPen(QPen(QColor("#e8e8e8"), 1))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(inner, 4, 4)
        step_x = inner.width() / 4
        step_y = inner.height() / 4
        for i in range(1, 4):
            x = inner.left() + step_x * i
            p.drawLine(QPointF(x, inner.top()), QPointF(x, inner.bottom()))
        for j in range(1, 4):
            y = inner.top() + step_y * j
            p.drawLine(QPointF(inner.left(), y), QPointF(inner.right(), y))

    elif kind == "title_bar":
        grad = QLinearGradient(inner.topLeft(), inner.bottomRight())
        grad.setColorAt(0, QColor("#1f3b77"))
        grad.setColorAt(1, QColor("#244c9a"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawRoundedRect(inner.adjusted(0, 4, 0, -28), 4, 4)
        for i, cx in enumerate([0.25, 0.55, 0.82]):
            p.setBrush(QColor("#ffffff") if i < 2 else QColor("#ff4d4f"))
            p.drawEllipse(QRectF(inner.left() + inner.width() * cx - 3, inner.top() + 8, 6, 6))

    elif kind == "login_card":
        p.setPen(QPen(QColor("#e8e8e8"), 1))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(inner, 8, 8)
        p.setBrush(QColor("#f5f5f5"))
        p.drawRoundedRect(inner.adjusted(10, 14, -10, -24), 4, 4)
        p.setBrush(QColor("#1677ff"))
        br = QRectF(inner.left() + 14, inner.bottom() - 22, inner.width() - 28, 14)
        p.drawRoundedRect(br, 5, 5)

    elif kind == "category_card":
        p.setPen(QPen(QColor("#e8e8e8"), 1))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(inner, 10, 10)
        p.setBrush(QColor("#1677ff"))
        p.drawRoundedRect(inner.adjusted(14, 28, -14, -14), 8, 8)

    elif kind == "report_full":
        p.setPen(QPen(QColor("#d9d9d9"), 1))
        p.setBrush(QColor("#f0f2f5"))
        p.drawRoundedRect(inner, 6, 6)
        cr = inner.adjusted(6, 6, -6, -8)
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(cr, 5, 5)
        p.setBrush(QColor("#1f3b77"))
        p.drawRect(QRectF(cr.left(), cr.top(), cr.width(), cr.height() * 0.15))
        p.setPen(QPen(QColor("#e8e8e8"), 0.5))
        for k in range(1, 4):
            y = cr.top() + cr.height() * 0.2 + k * 6
            p.drawLine(QPointF(cr.left() + 4, y), QPointF(cr.right() - 4, y))

    else:
        p.setPen(QPen(QColor("#cccccc"), 1))
        p.setBrush(QColor("#fafafa"))
        p.drawRoundedRect(inner, 4, 4)

    p.end()
    return pm
