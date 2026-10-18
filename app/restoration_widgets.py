"""Specialized UI widgets for DIP Studio Image Restoration Laboratory."""
from __future__ import annotations

import os
from pathlib import Path
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from utils.image_utils import to_qimage


def create_cloud_upload_pixmap(size: int = 28, color: str = "#2563eb") -> QPixmap:
    """Draw a minimalist cloud with upload arrow icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    qcolor = QColor(color)
    pen = QPen(qcolor, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = float(size)
    # Cloud base & lobes
    p = QPainterPath()
    p.moveTo(s * 0.22, s * 0.68)
    p.cubicTo(s * 0.08, s * 0.68, s * 0.08, s * 0.44, s * 0.26, s * 0.42)
    p.cubicTo(s * 0.28, s * 0.20, s * 0.58, s * 0.18, s * 0.66, s * 0.35)
    p.cubicTo(s * 0.88, s * 0.35, s * 0.92, s * 0.62, s * 0.78, s * 0.68)
    painter.drawPath(p)

    # Arrow pointing up through cloud base
    mid_x = s * 0.50
    painter.drawLine(QPointF(mid_x, s * 0.86), QPointF(mid_x, s * 0.45))
    painter.drawLine(QPointF(mid_x - s * 0.15, s * 0.60), QPointF(mid_x, s * 0.45))
    painter.drawLine(QPointF(mid_x + s * 0.15, s * 0.60), QPointF(mid_x, s * 0.45))

    painter.end()
    return pixmap


class ImageDropUploadArea(QFrame):
    """Interactive drag-and-drop file upload area and loaded image thumbnail chip."""

    fileDropped = Signal(str)
    chooseRequested = Signal()
    clearRequested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("imageDropUploadArea")
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self._is_drag_active = False

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(14, 12, 14, 12)
        self._layout.setSpacing(6)

        # 1. Empty State UI
        self.empty_widget = QWidget()
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setContentsMargins(0, 0, 0, 0)
        empty_layout.setSpacing(4)
        empty_layout.setAlignment(Qt.AlignCenter)

        self.icon_lbl = QLabel()
        self.icon_lbl.setAlignment(Qt.AlignCenter)
        self.icon_lbl.setPixmap(create_cloud_upload_pixmap(28, "#2563eb"))
        empty_layout.addWidget(self.icon_lbl)

        self.main_text = QLabel("Drag & drop image here or click to browse")
        self.main_text.setObjectName("dropAreaMainText")
        self.main_text.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(self.main_text)

        self.sub_text = QLabel("Supports PNG, JPG, JPEG, BMP up to 2048px")
        self.sub_text.setObjectName("dropAreaSubText")
        self.sub_text.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(self.sub_text)

        self._layout.addWidget(self.empty_widget)

        # 2. Loaded State UI
        self.loaded_widget = QWidget()
        loaded_layout = QHBoxLayout(self.loaded_widget)
        loaded_layout.setContentsMargins(0, 0, 0, 0)
        loaded_layout.setSpacing(10)

        self.thumb_lbl = QLabel()
        self.thumb_lbl.setObjectName("uploadThumb")
        self.thumb_lbl.setFixedSize(40, 40)
        self.thumb_lbl.setAlignment(Qt.AlignCenter)
        loaded_layout.addWidget(self.thumb_lbl)

        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(2)

        self.file_name_lbl = QLabel("image.png")
        self.file_name_lbl.setObjectName("uploadFileName")
        info_col.addWidget(self.file_name_lbl)

        self.file_meta_lbl = QLabel("1024 × 1024 • 245 KB")
        self.file_meta_lbl.setObjectName("uploadFileMeta")
        info_col.addWidget(self.file_meta_lbl)

        loaded_layout.addLayout(info_col, 1)

        # Buttons in loaded chip
        self.btn_change = QPushButton("Change")
        self.btn_change.setObjectName("uploadChangeBtn")
        self.btn_change.setCursor(Qt.PointingHandCursor)
        self.btn_change.clicked.connect(self.chooseRequested.emit)
        loaded_layout.addWidget(self.btn_change)

        self.btn_remove = QPushButton("Remove")
        self.btn_remove.setObjectName("uploadRemoveBtn")
        self.btn_remove.setCursor(Qt.PointingHandCursor)
        self.btn_remove.clicked.connect(self.clearRequested.emit)
        loaded_layout.addWidget(self.btn_remove)

        self._layout.addWidget(self.loaded_widget)
        self.loaded_widget.hide()

    def set_empty_state(self):
        """Show empty drop area."""
        self.loaded_widget.hide()
        self.empty_widget.show()
        self.setProperty("loaded", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_loaded_state(self, path: str, image=None):
        """Show loaded file thumbnail chip."""
        if not path and image is None:
            self.set_empty_state()
            return

        name = Path(path).name if path else "Uploaded Image"
        self.file_name_lbl.setText(name)

        size_kb = 0
        if path and os.path.exists(path):
            size_kb = os.path.getsize(path) / 1024

        dim_str = ""
        if image is not None:
            h, w = image.shape[:2]
            ch = 1 if image.ndim == 2 else image.shape[2]
            dim_str = f"{w} × {h} • {ch} ch"
            # Set thumbnail
            qimg = to_qimage(image)
            pix = QPixmap.fromImage(qimg).scaled(
                40, 40, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            self.thumb_lbl.setPixmap(pix)

        meta_str = f"{dim_str} • {size_kb:.1f} KB" if size_kb > 0 else dim_str
        self.file_meta_lbl.setText(meta_str)

        self.empty_widget.hide()
        self.loaded_widget.show()
        self.setProperty("loaded", True)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.empty_widget.isVisible():
            self.chooseRequested.emit()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                path = urls[0].toLocalFile()
                ext = Path(path).suffix.lower()
                if ext in {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}:
                    event.acceptProposedAction()
                    self._is_drag_active = True
                    self.setProperty("dragActive", True)
                    self.style().unpolish(self)
                    self.style().polish(self)
                    return
        event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self._is_drag_active = False
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)
        event.accept()

    def dropEvent(self, event: QDropEvent):
        self._is_drag_active = False
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)

        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if os.path.isfile(path):
                self.fileDropped.emit(path)
                event.acceptProposedAction()


class ParamSliderSpinRow(QWidget):
    """Accessible synchronized parameter control with SpinBox, Slider, and Nudge Buttons."""

    def __init__(
        self,
        title: str,
        min_val: float,
        max_val: float,
        step: float,
        default_val: float,
        decimals: int = 2,
        unit: str = "",
        tooltip: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.title = title
        self.decimals = decimals
        self.scale = 10 ** decimals
        self.unit = unit

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 4)
        layout.setSpacing(3)

        # Header: Label + Value Badge
        header_row = QHBoxLayout()
        header_row.setSpacing(6)

        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("paramLabelTitle")
        if tooltip:
            self.lbl_title.setToolTip(tooltip)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        if unit:
            unit_lbl = QLabel(unit)
            unit_lbl.setObjectName("paramUnitBadge")
            header_row.addWidget(unit_lbl)

        layout.addLayout(header_row)

        # Controls Row: [-] [SpinBox] [+] [Slider]
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(6)

        # Nudge Minus Button
        self.btn_minus = QPushButton("-")
        self.btn_minus.setObjectName("nudgeBtn")
        self.btn_minus.setFixedSize(26, 28)
        self.btn_minus.setCursor(Qt.PointingHandCursor)
        self.btn_minus.setToolTip(f"Decrease by {step}")
        self.btn_minus.clicked.connect(self._nudge_down)
        ctrl_row.addWidget(self.btn_minus)

        # Spinbox
        self.spinbox = QDoubleSpinBox()
        self.spinbox.setObjectName("paramSpinBox")
        self.spinbox.setRange(min_val, max_val)
        self.spinbox.setSingleStep(step)
        self.spinbox.setDecimals(decimals)
        self.spinbox.setValue(default_val)
        self.spinbox.setFixedHeight(28)
        self.spinbox.setFixedWidth(82)
        if tooltip:
            self.spinbox.setToolTip(tooltip)
        ctrl_row.addWidget(self.spinbox)

        # Nudge Plus Button
        self.btn_plus = QPushButton("+")
        self.btn_plus.setObjectName("nudgeBtn")
        self.btn_plus.setFixedSize(26, 28)
        self.btn_plus.setCursor(Qt.PointingHandCursor)
        self.btn_plus.setToolTip(f"Increase by {step}")
        self.btn_plus.clicked.connect(self._nudge_up)
        ctrl_row.addWidget(self.btn_plus)

        # Slider
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setObjectName("paramSlider")
        self.slider.setRange(int(round(min_val * self.scale)), int(round(max_val * self.scale)))
        self.slider.setSingleStep(max(1, int(round(step * self.scale))))
        self.slider.setPageStep(max(1, int(round(step * 5 * self.scale))))
        self.slider.setValue(int(round(default_val * self.scale)))
        self.slider.setFixedHeight(22)
        if tooltip:
            self.slider.setToolTip(tooltip)
        ctrl_row.addWidget(self.slider, 1)

        layout.addLayout(ctrl_row)

        # Synchronize
        self._updating = False
        self.spinbox.valueChanged.connect(self._on_spin_changed)
        self.slider.valueChanged.connect(self._on_slider_changed)

    def _on_spin_changed(self, val: float):
        if self._updating:
            return
        self._updating = True
        slider_val = int(round(val * self.scale))
        if self.slider.value() != slider_val:
            self.slider.setValue(slider_val)
        self._updating = False

    def _on_slider_changed(self, val: int):
        if self._updating:
            return
        self._updating = True
        spin_val = float(val) / self.scale
        if abs(self.spinbox.value() - spin_val) > 1e-9:
            self.spinbox.setValue(spin_val)
        self._updating = False

    def _nudge_down(self):
        self.spinbox.setValue(max(self.spinbox.minimum(), self.spinbox.value() - self.spinbox.singleStep()))

    def _nudge_up(self):
        self.spinbox.setValue(min(self.spinbox.maximum(), self.spinbox.value() + self.spinbox.singleStep()))

    def value(self) -> float:
        return self.spinbox.value()

    def setValue(self, val: float):
        self.spinbox.setValue(val)


class WorkflowStepIndicator(QFrame):
    """Modern horizontal 4-step progress tracker for restoration workflow."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("workflowStepIndicator")
        self.setFixedHeight(54)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
        layout.setSpacing(0)

        self.steps_data = [
            ("1", "Input", "Load Image"),
            ("2", "Gaussian Blur", "Apply PSF"),
            ("3", "Noise", "Add Noise"),
            ("4", "Restoration", "Inverse / Wiener"),
        ]

        self.step_widgets = []
        self.track_widgets = []

        for i, (num, title, sub) in enumerate(self.steps_data):
            # Step node widget
            node = QWidget()
            node_layout = QHBoxLayout(node)
            node_layout.setContentsMargins(4, 2, 4, 2)
            node_layout.setSpacing(8)

            circle = QLabel(num)
            circle.setObjectName("stepCircle")
            circle.setFixedSize(26, 26)
            circle.setAlignment(Qt.AlignCenter)
            node_layout.addWidget(circle)

            text_col = QVBoxLayout()
            text_col.setContentsMargins(0, 0, 0, 0)
            text_col.setSpacing(1)

            t_lbl = QLabel(title)
            t_lbl.setObjectName("stepTitle")
            text_col.addWidget(t_lbl)

            s_lbl = QLabel(sub)
            s_lbl.setObjectName("stepSubtitle")
            text_col.addWidget(s_lbl)

            node_layout.addLayout(text_col)
            layout.addWidget(node)

            self.step_widgets.append({
                "node": node,
                "circle": circle,
                "title": t_lbl,
                "subtitle": s_lbl,
                "num": num,
            })

            # Connecting track between steps
            if i < len(self.steps_data) - 1:
                track_frame = QFrame()
                track_frame.setObjectName("stepTrack")
                track_frame.setFixedHeight(2)
                track_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
                layout.addWidget(track_frame)
                self.track_widgets.append(track_frame)

        self.update_states(["active", "pending", "pending", "pending"])

    def update_states(self, states: list[str]):
        """Update step visuals: 'completed', 'active', or 'pending'."""
        for i, st in enumerate(states):
            if i >= len(self.step_widgets):
                break
            w = self.step_widgets[i]
            if st == "completed":
                w["circle"].setText("✓")
                w["circle"].setStyleSheet(
                    "background: #16a34a; color: #ffffff; border-radius: 13px; font-weight: 700; font-size: 13px;"
                )
                w["title"].setStyleSheet("color: #0f172a; font-weight: 700; font-size: 11.5px;")
                w["subtitle"].setStyleSheet("color: #16a34a; font-weight: 600; font-size: 10px;")
            elif st == "active":
                w["circle"].setText(w["num"])
                w["circle"].setStyleSheet(
                    "background: #2563eb; color: #ffffff; border-radius: 13px; font-weight: 700; font-size: 12px; border: 2px solid #bfdbfe;"
                )
                w["title"].setStyleSheet("color: #2563eb; font-weight: 700; font-size: 11.5px;")
                w["subtitle"].setStyleSheet("color: #3b82f6; font-weight: 600; font-size: 10px;")
            else:  # pending
                w["circle"].setText(w["num"])
                w["circle"].setStyleSheet(
                    "background: #e2e8f0; color: #64748b; border-radius: 13px; font-weight: 600; font-size: 11.5px;"
                )
                w["title"].setStyleSheet("color: #64748b; font-weight: 600; font-size: 11.5px;")
                w["subtitle"].setStyleSheet("color: #94a3b8; font-weight: 500; font-size: 10px;")

        for i, track in enumerate(self.track_widgets):
            # If the step before it is completed, track is colored
            if i < len(states) and states[i] == "completed":
                track.setStyleSheet("background: #16a34a; border-radius: 1px;")
            elif i < len(states) and states[i] == "active":
                track.setStyleSheet("background: #93c5fd; border-radius: 1px;")
            else:
                track.setStyleSheet("background: #e2e8f0; border-radius: 1px;")

    def update_from_project_data(self, data):
        """Derive states dynamically from ProjectData."""
        if data.original is None:
            self.update_states(["active", "pending", "pending", "pending"])
            return

        # An image is loaded
        if data.controlled:
            # Synthetic mode:
            # Step 1: Input is completed
            s1 = "completed"
            if data.degraded is None:
                s2 = "active"
                s3 = "pending"
                s4 = "pending"
            else:
                s2 = "completed"
                # If noise applied:
                if getattr(data, "noise", 0.0) > 0.0:
                    s3 = "completed"
                else:
                    s3 = "active"

                if data.inverse is not None or data.wiener is not None:
                    s4 = "completed"
                else:
                    s4 = "active"
            self.update_states([s1, s2, s3, s4])
        else:
            # Real blurred mode:
            # Step 1 & 2 & 3 are done because observation is already blurred
            s1 = "completed"
            s2 = "completed"
            s3 = "completed"
            s4 = "completed" if (data.inverse is not None or data.wiener is not None) else "active"
            self.update_states([s1, s2, s3, s4])


class ActionCardButton(QPushButton):
    """Prominent card-like action button with icon, bold title, and descriptive subtitle."""

    def __init__(
        self,
        title: str,
        subtitle: str,
        icon_pixmap: QPixmap,
        theme_color: str,
        hover_color: str,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._title = title
        self._subtitle = subtitle
        self._icon_pixmap = icon_pixmap
        self._theme_color = QColor(theme_color)
        self._hover_color = QColor(hover_color)
        self._is_hovered = False

        # Set text to title so existing tests assert btn.text() == title succeeds!
        self.setText(title)
        self.setFixedHeight(50)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def enterEvent(self, event):
        self._is_hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._is_hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = float(self.width())
        h = float(self.height())
        rect = QRectF(1.0, 1.0, w - 2.0, h - 2.0)

        # Background
        if not self.isEnabled():
            bg_color = QColor("#f1f5f9")
            border_color = QColor("#e2e8f0")
            title_color = QColor("#94a3b8")
            sub_color = QColor("#cbd5e1")
            icon_bg = QColor("#e2e8f0")
        elif self.isDown():
            bg_color = self._hover_color.darker(110)
            border_color = self._hover_color.darker(120)
            title_color = QColor("#ffffff")
            sub_color = QColor(255, 255, 255, 210)
            icon_bg = QColor(255, 255, 255, 45)
        elif self._is_hovered:
            bg_color = self._hover_color
            border_color = self._hover_color
            title_color = QColor("#ffffff")
            sub_color = QColor(255, 255, 255, 220)
            icon_bg = QColor(255, 255, 255, 50)
        else:
            bg_color = self._theme_color
            border_color = self._theme_color
            title_color = QColor("#ffffff")
            sub_color = QColor(255, 255, 255, 200)
            icon_bg = QColor(255, 255, 255, 40)

        painter.setPen(QPen(border_color, 1.2))
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(rect, 8.0, 8.0)

        # Left Icon circular badge
        badge_size = 32.0
        badge_x = 12.0
        badge_y = (h - badge_size) / 2.0
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(icon_bg))
        painter.drawRoundedRect(QRectF(badge_x, badge_y, badge_size, badge_size), 6.0, 6.0)

        # Draw icon
        if not self._icon_pixmap.isNull():
            icon_w = float(self._icon_pixmap.width())
            icon_h = float(self._icon_pixmap.height())
            ix = badge_x + (badge_size - icon_w) / 2.0
            iy = badge_y + (badge_size - icon_h) / 2.0
            painter.drawPixmap(int(round(ix)), int(round(iy)), self._icon_pixmap)

        # Title text
        text_x = badge_x + badge_size + 10.0
        title_font = QFont("Segoe UI", 10, QFont.Bold)
        painter.setFont(title_font)
        painter.setPen(title_color)
        painter.drawText(int(round(text_x)), int(round(h * 0.44)), self._title)

        # Subtitle text
        sub_font = QFont("Segoe UI", 8, QFont.Normal)
        painter.setFont(sub_font)
        painter.setPen(sub_color)
        painter.drawText(int(round(text_x)), int(round(h * 0.78)), self._subtitle)

        painter.end()
