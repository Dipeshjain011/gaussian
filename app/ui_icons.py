"""Procedural high-DPI vector icon and illustration generators for DIP Studio.
Guarantees crisp rendering without any external font or raster asset dependencies.
"""
from __future__ import annotations

import math
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


def create_aperture_pixmap(size: int = 36) -> QPixmap:
    """Draw a modern blue-to-purple gradient aperture / camera shutter symbol."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    center = QPointF(size / 2.0, size / 2.0)
    outer_radius = size * 0.46
    inner_radius = size * 0.17

    # Gradient from electric blue to purple
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#3b82f6"))
    grad.setColorAt(0.5, QColor("#6366f1"))
    grad.setColorAt(1.0, QColor("#a855f7"))

    num_blades = 6
    painter.setPen(Qt.NoPen)

    for i in range(num_blades):
        angle = i * (2 * math.pi / num_blades)
        next_angle = (i + 1) * (2 * math.pi / num_blades)

        p1 = QPointF(center.x() + outer_radius * math.cos(angle),
                     center.y() + outer_radius * math.sin(angle))
        p2 = QPointF(center.x() + outer_radius * math.cos(next_angle),
                     center.y() + outer_radius * math.sin(next_angle))
        p3 = QPointF(center.x() + inner_radius * math.cos(angle + 0.5),
                     center.y() + inner_radius * math.sin(angle + 0.5))

        path = QPainterPath()
        path.moveTo(p1)
        path.lineTo(p2)
        path.lineTo(p3)
        path.closeSubpath()

        # Slight shade variation for 3D depth
        blade_grad = QLinearGradient(p1, p3)
        blade_grad.setColorAt(0.0, QColor("#3b82f6"))
        blade_grad.setColorAt(1.0, QColor("#a855f7"))
        painter.setBrush(QBrush(blade_grad))
        painter.drawPath(path)

    # Central glowing pupil
    center_grad = QRadialGradient(center, inner_radius * 0.9)
    center_grad.setColorAt(0.0, QColor(255, 255, 255, 220))
    center_grad.setColorAt(0.6, QColor(147, 197, 253, 160))
    center_grad.setColorAt(1.0, QColor(15, 23, 42, 0))
    painter.setBrush(QBrush(center_grad))
    painter.drawEllipse(center, inner_radius * 0.85, inner_radius * 0.85)

    painter.end()
    return pixmap


def create_aperture_icon(size: int = 36) -> QIcon:
    return QIcon(create_aperture_pixmap(size))


def create_nav_icon(name: str, color: str = "#94a3b8", size: int = 18) -> QIcon:
    """Draw minimalist vector icons for the top navigation bar."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    pad = s * 0.15

    if name == "dashboard":
        # 4 rounded squares (2x2 grid)
        w = (s - 3 * pad) / 2.0
        for r in range(2):
            for c in range(2):
                x = pad + c * (w + pad * 0.5)
                y = pad + r * (w + pad * 0.5)
                painter.drawRoundedRect(QRectF(x, y, w, w), 2.0, 2.0)

    elif name == "restoration":
        # Magic wand / focus target
        c = s / 2.0
        r = s * 0.35
        painter.drawEllipse(QPointF(c, c), r, r)
        painter.drawEllipse(QPointF(c, c), r * 0.4, r * 0.4)
        painter.drawLine(QPointF(c, pad * 0.5), QPointF(c, pad * 1.5))
        painter.drawLine(QPointF(c, s - pad * 1.5), QPointF(c, s - pad * 0.5))
        painter.drawLine(QPointF(pad * 0.5, c), QPointF(pad * 1.5, c))
        painter.drawLine(QPointF(s - pad * 1.5, c), QPointF(s - pad * 0.5, c))

    elif name == "comparison":
        # Split comparison columns
        rect = QRectF(pad, pad, s - 2 * pad, s - 2 * pad)
        painter.drawRoundedRect(rect, 3.0, 3.0)
        mid_x = s / 2.0
        painter.drawLine(QPointF(mid_x, pad), QPointF(mid_x, s - pad))

    elif name == "frequency":
        # Waveform / spectrum curve
        path = QPainterPath()
        path.moveTo(pad, s * 0.5)
        path.quadTo(s * 0.3, pad, s * 0.5, s * 0.5)
        path.quadTo(s * 0.7, s - pad, s - pad, s * 0.5)
        painter.drawPath(path)

    elif name == "experiments":
        # Science beaker / flask
        path = QPainterPath()
        path.moveTo(s * 0.4, pad)
        path.lineTo(s * 0.6, pad)
        path.moveTo(s * 0.45, pad)
        path.lineTo(s * 0.45, s * 0.35)
        path.lineTo(pad * 1.2, s - pad)
        path.lineTo(s - pad * 1.2, s - pad)
        path.lineTo(s * 0.55, s * 0.35)
        path.lineTo(s * 0.55, pad)
        painter.drawPath(path)

    elif name == "export":
        # Tray with downward arrow
        painter.drawLine(QPointF(pad, s * 0.65), QPointF(pad, s - pad))
        painter.drawLine(QPointF(pad, s - pad), QPointF(s - pad, s - pad))
        painter.drawLine(QPointF(s - pad, s - pad), QPointF(s - pad, s * 0.65))
        # Arrow down
        painter.drawLine(QPointF(s / 2.0, pad), QPointF(s / 2.0, s * 0.7))
        painter.drawLine(QPointF(s * 0.32, s * 0.52), QPointF(s / 2.0, s * 0.7))
        painter.drawLine(QPointF(s * 0.68, s * 0.52), QPointF(s / 2.0, s * 0.7))

    elif name == "info":
        # Circle-i
        c = s / 2.0
        painter.drawEllipse(QPointF(c, c), s * 0.38, s * 0.38)
        painter.drawLine(QPointF(c, s * 0.35), QPointF(c, s * 0.35))
        painter.drawLine(QPointF(c, s * 0.48), QPointF(c, s * 0.68))

    else:
        # Default dot
        painter.drawEllipse(QPointF(s / 2.0, s / 2.0), 3.0, 3.0)

    painter.end()
    return QIcon(pixmap)


def create_theme_tool_icon(category_name: str, theme_color: str, size: int = 48) -> QPixmap:
    """Create a vibrant themed rounded-square icon for the 6 DIP tool cards."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    base = QColor(theme_color)
    bg_color = QColor(base.red(), base.green(), base.blue(), 32)
    border_color = QColor(base.red(), base.green(), base.blue(), 80)

    # Rounded background
    rect = QRectF(2, 2, size - 4, size - 4)
    painter.setPen(QPen(border_color, 1.2))
    painter.setBrush(QBrush(bg_color))
    painter.drawRoundedRect(rect, 12, 12)

    # Icon symbol
    pen = QPen(base, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    c = s / 2.0

    if category_name == "basic":
        # Layers / Image Transform / Crop Symbol
        pad = s * 0.28
        painter.drawRoundedRect(QRectF(pad, pad, s * 0.38, s * 0.38), 3, 3)
        painter.drawRoundedRect(QRectF(pad + s * 0.12, pad + s * 0.12, s * 0.38, s * 0.38), 3, 3)

    elif category_name == "intensity":
        # Sun / Brightness / Contrast curve
        r = s * 0.18
        painter.drawEllipse(QPointF(c, c), r, r)
        # Rays
        for i in range(8):
            ang = i * (math.pi / 4.0)
            p1 = QPointF(c + (r + 3) * math.cos(ang), c + (r + 3) * math.sin(ang))
            p2 = QPointF(c + (r + 7) * math.cos(ang), c + (r + 7) * math.sin(ang))
            painter.drawLine(p1, p2)

    elif category_name == "enhancement":
        # Sparkles / Magic Wand
        p = QPainterPath()
        p.moveTo(c, s * 0.22)
        p.quadTo(c, c, s * 0.78, c)
        p.quadTo(c, c, c, s * 0.78)
        p.quadTo(c, c, s * 0.22, c)
        p.quadTo(c, c, c, s * 0.22)
        painter.fillPath(p, QBrush(base))
        painter.drawPath(p)

    elif category_name == "histogram":
        # Histogram vertical bars
        bars = [0.35, 0.65, 0.9, 0.5, 0.75]
        bar_w = s * 0.08
        gap = s * 0.04
        start_x = c - (len(bars) * (bar_w + gap)) / 2.0 + gap / 2.0
        base_y = s * 0.74
        max_h = s * 0.44

        painter.setBrush(QBrush(base))
        painter.setPen(Qt.NoPen)
        for i, val in enumerate(bars):
            h = max_h * val
            bx = start_x + i * (bar_w + gap)
            by = base_y - h
            painter.drawRoundedRect(QRectF(bx, by, bar_w, h), 2, 2)

    elif category_name == "spatial":
        # 3x3 Matrix Grid / Filter Kernel
        pad = s * 0.26
        grid_w = s - 2 * pad
        step = grid_w / 3.0
        painter.setPen(QPen(base, 1.8, Qt.SolidLine, Qt.RoundCap))
        # Draw bounding rounded box
        painter.drawRoundedRect(QRectF(pad, pad, grid_w, grid_w), 3, 3)
        painter.drawLine(QPointF(pad + step, pad), QPointF(pad + step, pad + grid_w))
        painter.drawLine(QPointF(pad + 2 * step, pad), QPointF(pad + 2 * step, pad + grid_w))
        painter.drawLine(QPointF(pad, pad + step), QPointF(pad + grid_w, pad + step))
        painter.drawLine(QPointF(pad, pad + 2 * step), QPointF(pad + grid_w, pad + 2 * step))

    elif category_name == "edges":
        # Wave contour / Edge detection gradient lines
        path = QPainterPath()
        path.moveTo(s * 0.22, s * 0.7)
        path.lineTo(s * 0.42, s * 0.3)
        path.lineTo(s * 0.58, s * 0.62)
        path.lineTo(s * 0.78, s * 0.28)
        painter.setPen(QPen(base, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(path)
        # Small gradient dots
        painter.setBrush(QBrush(base))
        painter.drawEllipse(QPointF(s * 0.42, s * 0.3), 2.5, 2.5)
        painter.drawEllipse(QPointF(s * 0.78, s * 0.28), 2.5, 2.5)

    else:
        painter.drawEllipse(QPointF(c, c), 6, 6)

    painter.end()
    return pixmap


def create_circular_arrow_pixmap(color: str = "#2563eb", bg: str = "#eff6ff", size: int = 34) -> QPixmap:
    """Create a circular arrow button icon for cards."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    rect = QRectF(1, 1, size - 2, size - 2)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(QColor(bg)))
    painter.drawEllipse(rect)

    # Right arrow (→)
    pen = QPen(QColor(color), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    c = size / 2.0
    w = size * 0.22
    painter.drawLine(QPointF(c - w * 0.7, c), QPointF(c + w * 0.7, c))
    painter.drawLine(QPointF(c + w * 0.2, c - w * 0.55), QPointF(c + w * 0.7, c))
    painter.drawLine(QPointF(c + w * 0.2, c + w * 0.55), QPointF(c + w * 0.7, c))

    painter.end()
    return pixmap


def create_refresh_icon(color: str = "#64748b", size: int = 28) -> QPixmap:
    """Create a subtle circular refresh arrow for the restoration preview header."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    c = size / 2.0
    r = size * 0.34
    pen = QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    # Arc 300 degrees
    path = QPainterPath()
    path.arcMoveTo(QRectF(c - r, c - r, 2 * r, 2 * r), 45)
    path.arcTo(QRectF(c - r, c - r, 2 * r, 2 * r), 45, 275)
    painter.drawPath(path)

    # Arrow tip at the end of the arc
    tip_x = c + r * math.cos(math.radians(40))
    tip_y = c - r * math.sin(math.radians(40))
    arrow = QPainterPath()
    arrow.moveTo(tip_x - 3, tip_y - 4)
    arrow.lineTo(tip_x, tip_y)
    arrow.lineTo(tip_x + 4, tip_y - 2)
    painter.drawPath(arrow)

    painter.end()
    return pixmap


def create_search_icon(color: str = "#94a3b8", size: int = 16) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    pen = QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap)
    painter.setPen(pen)
    r = size * 0.32
    c = size * 0.4
    painter.drawEllipse(QPointF(c, c), r, r)
    painter.drawLine(QPointF(c + r * 0.7, c + r * 0.7), QPointF(size - 2, size - 2))

    painter.end()
    return pixmap


def create_avatar_pixmap(initials: str = "DJ", size: int = 34) -> QPixmap:
    """Create a modern user profile avatar with initials."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    # Deep blue / purple gradient background
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#3b82f6"))
    grad.setColorAt(1.0, QColor("#8b5cf6"))

    rect = QRectF(1, 1, size - 2, size - 2)
    painter.setPen(QPen(QColor(255, 255, 255, 60), 1))
    painter.setBrush(QBrush(grad))
    painter.drawEllipse(rect)

    # Initials text
    painter.setPen(QColor("#ffffff"))
    font = QFont("Segoe UI", int(size * 0.36), QFont.Bold)
    font.setLetterSpacing(QFont.AbsoluteSpacing, 0.5)
    painter.setFont(font)
    painter.drawText(rect, Qt.AlignCenter, initials)

    painter.end()
    return pixmap


class HeroIllustrationWidget(QWidget):
    """Decorative blue-purple digital image processing vector illustration for the Hero Card."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumSize(180, 160)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.55
        cy = h * 0.5

        # 1. Soft radial background glow
        glow = QRadialGradient(cx, cy, max(w, h) * 0.6)
        glow.setColorAt(0.0, QColor(99, 102, 241, 45))
        glow.setColorAt(0.5, QColor(168, 85, 247, 25))
        glow.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(glow))
        painter.drawEllipse(QPointF(cx, cy), w * 0.55, h * 0.55)

        # 2. Concentric frequency/aperture rings
        radii = [25, 45, 68, 92, 118]
        for idx, r in enumerate(radii):
            if r > min(w, h) * 0.7:
                continue
            alpha = int(70 - idx * 10)
            pen = QPen(QColor(99, 102, 241, max(15, alpha)), 1.2, Qt.DashLine if idx % 2 == 1 else Qt.SolidLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QPointF(cx, cy), r, r)

        # 3. Wave curves (representing frequency domain sine harmonics)
        for offset, color_alpha in ((0, 60), (12, 40), (-12, 35)):
            wave_path = QPainterPath()
            wave_path.moveTo(w * 0.1, cy + offset + 15)
            wave_path.cubicTo(w * 0.35, cy + offset - 40, w * 0.65, cy + offset + 40, w * 0.95, cy + offset - 20)
            painter.setPen(QPen(QColor(139, 92, 246, color_alpha), 1.8, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(wave_path)

        # 4. Central gradient aperture lens
        iris_grad = QLinearGradient(cx - 24, cy - 24, cx + 24, cy + 24)
        iris_grad.setColorAt(0.0, QColor("#2563eb"))
        iris_grad.setColorAt(0.5, QColor("#7c3aed"))
        iris_grad.setColorAt(1.0, QColor("#c084fc"))
        painter.setPen(QPen(QColor(255, 255, 255, 200), 2.0))
        painter.setBrush(QBrush(iris_grad))
        painter.drawEllipse(QPointF(cx, cy), 22, 22)

        # Inner highlight
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(255, 255, 255, 210)))
        painter.drawEllipse(QPointF(cx - 5, cy - 6), 5, 5)

        # 5. Glowing floating nodes (pixel coordinates)
        nodes = [
            (cx - 55, cy - 35, "#3b82f6", 4.0),
            (cx + 60, cy - 40, "#a855f7", 5.0),
            (cx + 45, cy + 45, "#6366f1", 4.5),
            (cx - 40, cy + 50, "#06b6d4", 3.5),
            (cx + 80, cy + 10, "#8b5cf6", 3.0),
        ]
        for nx, ny, color_hex, size in nodes:
            c_node = QColor(color_hex)
            # Halo
            painter.setBrush(QBrush(QColor(c_node.red(), c_node.green(), c_node.blue(), 60)))
            painter.drawEllipse(QPointF(nx, ny), size * 2.2, size * 2.2)
            # Core
            painter.setBrush(QBrush(c_node))
            painter.drawEllipse(QPointF(nx, ny), size, size)

        painter.end()


def create_gear_pixmap(size: int = 16, color: str = "#475569") -> QPixmap:
    """Draw a minimalist gear / settings icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    cx = size / 2.0
    cy = size / 2.0
    r_outer = size * 0.42
    r_inner = size * 0.18

    # Draw center hole
    painter.drawEllipse(QPointF(cx, cy), r_inner, r_inner)

    # Draw 6 teeth around circumference
    teeth = 6
    for i in range(teeth):
        angle = i * (2 * math.pi / teeth)
        x1 = cx + (r_outer - 1.5) * math.cos(angle)
        y1 = cy + (r_outer - 1.5) * math.sin(angle)
        x2 = cx + r_outer * math.cos(angle)
        y2 = cy + r_outer * math.sin(angle)
        painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    painter.drawEllipse(QPointF(cx, cy), r_outer - 1.5, r_outer - 1.5)
    painter.end()
    return pixmap


def create_folder_pixmap(size: int = 14, color: str = "#475569") -> QPixmap:
    """Draw a minimalist folder icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    path = QPainterPath()
    # Folder tab and body
    path.moveTo(s * 0.12, s * 0.28)
    path.lineTo(s * 0.42, s * 0.28)
    path.lineTo(s * 0.54, s * 0.38)
    path.lineTo(s * 0.88, s * 0.38)
    path.lineTo(s * 0.88, s * 0.82)
    path.lineTo(s * 0.12, s * 0.82)
    path.closeSubpath()
    painter.drawPath(path)

    painter.end()
    return pixmap


def create_info_circle_pixmap(size: int = 16, color: str = "#2563eb") -> QPixmap:
    """Draw a clean info circle icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    cx = size / 2.0
    cy = size / 2.0
    r = size * 0.42
    painter.drawEllipse(QPointF(cx, cy), r, r)

    # 'i' dot
    painter.setBrush(QBrush(qcolor))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPointF(cx, cy - r * 0.38), 1.0, 1.0)

    # 'i' stem
    painter.setPen(QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap))
    painter.drawLine(QPointF(cx, cy - r * 0.05), QPointF(cx, cy + r * 0.45))

    painter.end()
    return pixmap


def create_play_pixmap(size: int = 12, color: str = "#ffffff") -> QPixmap:
    """Draw a minimalist solid right-pointing play triangle."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(qcolor))

    s = float(size)
    path = QPainterPath()
    path.moveTo(s * 0.25, s * 0.18)
    path.lineTo(s * 0.82, s * 0.5)
    path.lineTo(s * 0.25, s * 0.82)
    path.closeSubpath()
    painter.drawPath(path)

    painter.end()
    return pixmap


def create_export_pixmap(size: int = 14, color: str = "#2563eb") -> QPixmap:
    """Draw a minimalist export/upload arrow icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    # Bottom tray
    path = QPainterPath()
    path.moveTo(s * 0.18, s * 0.58)
    path.lineTo(s * 0.18, s * 0.82)
    path.lineTo(s * 0.82, s * 0.82)
    path.lineTo(s * 0.82, s * 0.58)
    painter.drawPath(path)

    # Arrow stem
    painter.drawLine(QPointF(s * 0.5, s * 0.65), QPointF(s * 0.5, s * 0.18))
    # Arrow head
    arrow_head = QPainterPath()
    arrow_head.moveTo(s * 0.32, s * 0.35)
    arrow_head.lineTo(s * 0.5, s * 0.18)
    arrow_head.lineTo(s * 0.68, s * 0.35)
    painter.drawPath(arrow_head)

    painter.end()
    return pixmap


def create_book_pixmap(size: int = 14, color: str = "#2563eb") -> QPixmap:
    """Draw a minimalist open book / documentation vector icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    # Left page
    p_left = QPainterPath()
    p_left.moveTo(s * 0.5, s * 0.3)
    p_left.cubicTo(s * 0.38, s * 0.22, s * 0.25, s * 0.25, s * 0.15, s * 0.28)
    p_left.lineTo(s * 0.15, s * 0.78)
    p_left.cubicTo(s * 0.25, s * 0.75, s * 0.38, s * 0.72, s * 0.5, s * 0.8)
    p_left.closeSubpath()
    painter.drawPath(p_left)

    # Right page
    p_right = QPainterPath()
    p_right.moveTo(s * 0.5, s * 0.3)
    p_right.cubicTo(s * 0.62, s * 0.22, s * 0.75, s * 0.25, s * 0.85, s * 0.28)
    p_right.lineTo(s * 0.85, s * 0.78)
    p_right.cubicTo(s * 0.75, s * 0.75, s * 0.62, s * 0.72, s * 0.5, s * 0.8)
    p_right.closeSubpath()
    painter.drawPath(p_right)

    painter.end()
    return pixmap


def create_lightbulb_pixmap(size: int = 16, color: str = "#2563eb") -> QPixmap:
    """Draw a minimalist lightbulb vector icon for insights/observations."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    # Bulb outline
    p = QPainterPath()
    p.moveTo(s * 0.35, s * 0.68)
    p.cubicTo(s * 0.25, s * 0.55, s * 0.22, s * 0.38, s * 0.35, s * 0.24)
    p.cubicTo(s * 0.42, s * 0.16, s * 0.58, s * 0.16, s * 0.65, s * 0.24)
    p.cubicTo(s * 0.78, s * 0.38, s * 0.75, s * 0.55, s * 0.65, s * 0.68)
    painter.drawPath(p)

    # Base lines
    painter.drawLine(QPointF(s * 0.38, s * 0.76), QPointF(s * 0.62, s * 0.76))
    painter.drawLine(QPointF(s * 0.42, s * 0.85), QPointF(s * 0.58, s * 0.85))

    painter.end()
    return pixmap


def create_math_pixmap(size: int = 16, color: str = "#2563eb") -> QPixmap:
    """Draw a minimalist Sigma summation / math formula vector icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    path = QPainterPath()
    path.moveTo(s * 0.75, s * 0.2)
    path.lineTo(s * 0.25, s * 0.2)
    path.lineTo(s * 0.52, s * 0.5)
    path.lineTo(s * 0.25, s * 0.8)
    path.lineTo(s * 0.75, s * 0.8)
    painter.drawPath(path)

    painter.end()
    return pixmap


def create_stop_pixmap(size: int = 14, color: str = "#dc2626") -> QPixmap:
    """Draw a minimalist solid stop square."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(qcolor))

    s = float(size)
    m = s * 0.22
    painter.drawRoundedRect(QRectF(m, m, s - 2 * m, s - 2 * m), 2, 2)

    painter.end()
    return pixmap


def create_table_pixmap(size: int = 15, color: str = "#2563eb") -> QPixmap:
    """Draw a minimalist grid table vector icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    pad = s * 0.15
    w = s - 2 * pad
    painter.drawRoundedRect(QRectF(pad, pad, w, w), 2, 2)

    # Header line
    painter.drawLine(QPointF(pad, pad + w * 0.38), QPointF(pad + w, pad + w * 0.38))
    # Vertical divider
    painter.drawLine(QPointF(pad + w * 0.45, pad + w * 0.38), QPointF(pad + w * 0.45, pad + w))

    painter.end()
    return pixmap


def create_chart_pixmap(size: int = 15, color: str = "#2563eb") -> QPixmap:
    """Draw a minimalist line chart / graph vector icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    pad = s * 0.15

    # Axes
    painter.drawLine(QPointF(pad, pad), QPointF(pad, s - pad))
    painter.drawLine(QPointF(pad, s - pad), QPointF(s - pad, s - pad))

    # Trend line with nodes
    p1 = QPointF(pad + (s - 2 * pad) * 0.15, s - pad - (s - 2 * pad) * 0.3)
    p2 = QPointF(pad + (s - 2 * pad) * 0.5, s - pad - (s - 2 * pad) * 0.7)
    p3 = QPointF(s - pad - (s - 2 * pad) * 0.1, s - pad - (s - 2 * pad) * 0.5)

    path = QPainterPath()
    path.moveTo(p1)
    path.lineTo(p2)
    path.lineTo(p3)
    painter.drawPath(path)

    painter.setBrush(QBrush(qcolor))
    r = 1.6
    painter.drawEllipse(p1, r, r)
    painter.drawEllipse(p2, r, r)
    painter.drawEllipse(p3, r, r)

    painter.end()
    return pixmap


def create_blur_pixmap(size: int = 16, color: str = "#ffffff") -> QPixmap:
    """Draw a Gaussian blur ripples / focus target icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    c = s / 2.0
    painter.drawEllipse(QPointF(c, c), s * 0.38, s * 0.38)
    painter.drawEllipse(QPointF(c, c), s * 0.18, s * 0.18)
    # 4 focus tick marks
    painter.drawLine(QPointF(c, 1.5), QPointF(c, s * 0.22))
    painter.drawLine(QPointF(c, s - s * 0.22), QPointF(c, s - 1.5))
    painter.drawLine(QPointF(1.5, c), QPointF(s * 0.22, c))
    painter.drawLine(QPointF(s - s * 0.22, c), QPointF(s - 1.5, c))

    painter.end()
    return pixmap


def create_noise_pixmap(size: int = 16, color: str = "#ffffff") -> QPixmap:
    """Draw a stochastic / noise scatter waveform vector icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    p = QPainterPath()
    p.moveTo(s * 0.12, s * 0.50)
    p.lineTo(s * 0.26, s * 0.25)
    p.lineTo(s * 0.38, s * 0.75)
    p.lineTo(s * 0.50, s * 0.20)
    p.lineTo(s * 0.62, s * 0.80)
    p.lineTo(s * 0.74, s * 0.35)
    p.lineTo(s * 0.88, s * 0.50)
    painter.drawPath(p)

    # 2 random noise particle dots
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(qcolor))
    painter.drawEllipse(QPointF(s * 0.24, s * 0.75), 1.0, 1.0)
    painter.drawEllipse(QPointF(s * 0.76, s * 0.22), 1.0, 1.0)

    painter.end()
    return pixmap


def create_wand_pixmap(size: int = 16, color: str = "#ffffff") -> QPixmap:
    """Draw a magic restoration wand / sharp filter icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    # Wand stick
    painter.drawLine(QPointF(s * 0.20, s * 0.80), QPointF(s * 0.62, s * 0.38))

    # Sparkle tip
    tip = QPointF(s * 0.72, s * 0.28)
    painter.drawLine(QPointF(tip.x() - 3.5, tip.y()), QPointF(tip.x() + 3.5, tip.y()))
    painter.drawLine(QPointF(tip.x(), tip.y() - 3.5), QPointF(tip.x(), tip.y() + 3.5))

    painter.end()
    return pixmap


def create_wave_pixmap(size: int = 16, color: str = "#ffffff") -> QPixmap:
    """Draw a smooth regularized harmonic curve / Wiener spectrum icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    p = QPainterPath()
    p.moveTo(s * 0.15, s * 0.50)
    p.cubicTo(s * 0.32, s * 0.18, s * 0.40, s * 0.18, s * 0.50, s * 0.50)
    p.cubicTo(s * 0.60, s * 0.82, s * 0.68, s * 0.82, s * 0.85, s * 0.50)
    painter.drawPath(p)

    painter.end()
    return pixmap


def create_reset_pixmap(size: int = 14, color: str = "#64748b") -> QPixmap:
    """Draw a circular reset / undo arrow."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    c = s / 2.0
    r = s * 0.35
    rect = QRectF(c - r, c - r, 2 * r, 2 * r)
    painter.drawArc(rect, 45 * 16, 270 * 16)

    # Arrowhead
    p_arrow = QPointF(c + r * math.cos(math.radians(45)), c - r * math.sin(math.radians(45)))
    painter.drawLine(p_arrow, QPointF(p_arrow.x() + 2.5, p_arrow.y() - 2.5))
    painter.drawLine(p_arrow, QPointF(p_arrow.x() - 1.0, p_arrow.y() - 3.5))

    painter.end()
    return pixmap


def create_expand_pixmap(size: int = 14, color: str = "#64748b") -> QPixmap:
    """Draw 4 outward corners for expand/fullscreen."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    m = s * 0.18
    arm = s * 0.24

    # Top-left
    painter.drawLine(QPointF(m, m + arm), QPointF(m, m))
    painter.drawLine(QPointF(m, m), QPointF(m + arm, m))
    # Top-right
    painter.drawLine(QPointF(s - m - arm, m), QPointF(s - m, m))
    painter.drawLine(QPointF(s - m, m), QPointF(s - m, m + arm))
    # Bottom-left
    painter.drawLine(QPointF(m, s - m - arm), QPointF(m, s - m))
    painter.drawLine(QPointF(m, s - m), QPointF(m + arm, s - m))
    # Bottom-right
    painter.drawLine(QPointF(s - m - arm, s - m), QPointF(s - m, s - m))
    painter.drawLine(QPointF(s - m, s - m), QPointF(s - m, s - m - arm))

    painter.end()
    return pixmap
