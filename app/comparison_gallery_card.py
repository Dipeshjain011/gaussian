"""Scientific gallery card and modal expander for DIP Studio Restoration Comparison."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from utils.image_utils import save_image, to_qimage


def _draw_gallery_placeholder_icon(size: int = 32) -> QPixmap:
    """Draw a minimalist vector photo frame for gallery cards."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    s = float(size)
    pen = QPen(QColor("#94a3b8"), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    margin = s * 0.12
    frame_w = s - 2 * margin
    painter.drawRoundedRect(QRectF(margin, margin, frame_w, frame_w), 3, 3)

    # Small circle
    painter.drawEllipse(QPointF(s * 0.35, s * 0.35), s * 0.07, s * 0.07)

    # Mountain
    path = QPainterPath()
    path.moveTo(margin + 2, s - margin - 2)
    path.lineTo(s * 0.42, s * 0.52)
    path.lineTo(s * 0.58, s * 0.65)
    path.lineTo(s * 0.72, s * 0.48)
    path.lineTo(s - margin - 2, s - margin - 2)
    painter.drawPath(path)

    painter.end()
    return pixmap


class ImageExpandModal(QDialog):
    """Clean scientific modal dialog for inspecting images at full resolution."""

    def __init__(self, image: np.ndarray, title: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{title} — Full Resolution Inspector")
        self.resize(850, 680)
        self.image = image
        self.zoom = 1.0
        self.fit_mode = True
        self._pixmap = QPixmap.fromImage(to_qimage(image))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        # Header with title and dimensions
        hdr = QHBoxLayout()
        h, w = image.shape[:2]
        ch = 1 if image.ndim == 2 else image.shape[2]
        title_lbl = QLabel(f"<b>{title}</b>  <span style='color: #64748b;'>({w} × {h} • {ch} ch)</span>")
        title_lbl.setStyleSheet("font-size: 13px; color: #0f172a;")
        hdr.addWidget(title_lbl)
        hdr.addStretch()

        # Toolbar controls
        for txt, tip, slot in (
            ("−", "Zoom out", self.zoom_out),
            ("Fit", "Fit to window", self.fit_to_window),
            ("100%", "Original scale", self.reset_zoom),
            ("+", "Zoom in", self.zoom_in),
            ("Save Image", "Save to disk", self.save),
        ):
            btn = QPushButton(txt)
            btn.setToolTip(tip)
            btn.clicked.connect(slot)
            hdr.addWidget(btn)

        layout.addLayout(hdr)

        # Scrollable image view
        self.scroll = QScrollArea()
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setStyleSheet("background: #0f172a; border-radius: 6px;")
        self.lbl = QLabel()
        self.lbl.setAlignment(Qt.AlignCenter)
        self.scroll.setWidget(self.lbl)
        layout.addWidget(self.scroll, 1)

        self.render()

    def render(self):
        if self._pixmap.isNull():
            return
        v_size = self.scroll.viewport().size()
        if self.fit_mode and v_size.width() > 10 and v_size.height() > 10:
            scale = min(
                v_size.width() / self._pixmap.width(),
                v_size.height() / self._pixmap.height(),
            )
            scale = max(0.01, scale * self.zoom)
        else:
            scale = self.zoom

        w = max(1, round(self._pixmap.width() * scale))
        h = max(1, round(self._pixmap.height() * scale))
        scaled = self._pixmap.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.lbl.setPixmap(scaled)
        self.lbl.resize(scaled.size())

    def zoom_in(self):
        self.zoom = min(8.0, self.zoom * 1.25)
        self.fit_mode = False
        self.render()

    def zoom_out(self):
        self.zoom = max(0.05, self.zoom / 1.25)
        self.fit_mode = False
        self.render()

    def reset_zoom(self):
        self.zoom = 1.0
        self.fit_mode = False
        self.render()

    def fit_to_window(self):
        self.zoom = 1.0
        self.fit_mode = True
        self.render()

    def save(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save image", "restoration_result.png", "PNG (*.png);;JPEG (*.jpg);;TIFF (*.tiff)"
        )
        if path and not save_image(path, self.image):
            QMessageBox.warning(self, "Save Failed", "The image could not be saved.")


class ComparisonGalleryCard(QFrame):
    """Equal-width card in the 5-card Restoration Comparison gallery."""

    def __init__(self, title: str, dot_color: str = "#2563eb", helper_text: str = ""):
        super().__init__()
        self.card_title = title
        self.dot_color = dot_color
        self.helper_text = helper_text
        self.image: np.ndarray | None = None
        self._pixmap: QPixmap | None = None

        self.setObjectName("comparisonGalleryCard")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(180)
        self.setMinimumWidth(150)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(6)

        # Header: colored dot + title + expand icon
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        # Small colored indicator dot
        dot = QLabel()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background-color: {dot_color}; border-radius: 4px;")
        header.addWidget(dot)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("galleryCardTitle")
        header.addWidget(self.title_label, 1)

        # Top-right expand button
        self.expand_btn = QPushButton("⛶")
        self.expand_btn.setObjectName("expandBtn")
        self.expand_btn.setToolTip("Enlarge image preview")
        self.expand_btn.setFixedSize(20, 20)
        self.expand_btn.setCursor(Qt.PointingHandCursor)
        self.expand_btn.clicked.connect(self.expand_image)
        self.expand_btn.hide()
        header.addWidget(self.expand_btn)

        layout.addLayout(header)

        # Divider
        sep = QFrame()
        sep.setObjectName("cardSeparator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        # Body: Placeholder or Image View
        self.body_container = QWidget()
        body_layout = QVBoxLayout(self.body_container)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # Placeholder box
        self.placeholder_widget = QFrame()
        self.placeholder_widget.setObjectName("placeholderBox")
        placeholder_layout = QVBoxLayout(self.placeholder_widget)
        placeholder_layout.setContentsMargins(8, 14, 8, 14)
        placeholder_layout.setSpacing(4)
        placeholder_layout.setAlignment(Qt.AlignCenter)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(_draw_gallery_placeholder_icon(28))
        icon_lbl.setAlignment(Qt.AlignCenter)
        placeholder_layout.addWidget(icon_lbl)

        status_lbl = QLabel("No image")
        status_lbl.setObjectName("placeholderMainText")
        status_lbl.setAlignment(Qt.AlignCenter)
        placeholder_layout.addWidget(status_lbl)

        if helper_text:
            desc_lbl = QLabel(helper_text)
            desc_lbl.setObjectName("placeholderHelperText")
            desc_lbl.setAlignment(Qt.AlignCenter)
            desc_lbl.setWordWrap(True)
            placeholder_layout.addWidget(desc_lbl)

        body_layout.addWidget(self.placeholder_widget, 1)

        # Active image label
        self.image_label = QLabel()
        self.image_label.setObjectName("galleryImageLabel")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image_label.hide()
        body_layout.addWidget(self.image_label, 1)

        layout.addWidget(self.body_container, 1)

    def set_image(self, image: np.ndarray | None):
        self.image = image
        if image is None:
            self._pixmap = None
            self.image_label.hide()
            self.expand_btn.hide()
            self.placeholder_widget.show()
        else:
            self._pixmap = QPixmap.fromImage(to_qimage(image))
            self.placeholder_widget.hide()
            self.image_label.show()
            self.expand_btn.show()
            self.render()

    def set_title(self, title: str):
        self.card_title = title
        self.title_label.setText(title)

    def render(self):
        if self._pixmap is None or self._pixmap.isNull():
            return
        target_size = self.image_label.size()
        if target_size.width() <= 10 or target_size.height() <= 10:
            QTimer.singleShot(15, self.render)
            return
        scaled = self._pixmap.scaled(target_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.image is not None:
            QTimer.singleShot(0, self.render)

    def expand_image(self):
        if self.image is not None:
            dlg = ImageExpandModal(self.image, self.card_title, self.window())
            dlg.exec()
