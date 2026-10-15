"""Clean scientific image result card for DIP Studio Image Restoration.
Provides a neutral dashed-border placeholder when empty and an aspect-ratio-preserved
image display with zoom/save toolbar when an image is available.
"""
from __future__ import annotations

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
    QAbstractScrollArea,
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


def _draw_placeholder_icon(size: int = 40) -> QPixmap:
    """Draw a minimalist image frame vector icon for empty state."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    s = float(size)
    pen = QPen(QColor("#94a3b8"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    # Rounded outer photo frame
    margin = s * 0.12
    frame_w = s - 2 * margin
    painter.drawRoundedRect(QRectF(margin, margin, frame_w, frame_w), 4, 4)

    # Sun circle
    sun_c = QPointF(s * 0.35, s * 0.35)
    painter.drawEllipse(sun_c, s * 0.08, s * 0.08)

    # Mountain peaks
    path = QPainterPath()
    path.moveTo(margin + 3, s - margin - 3)
    path.lineTo(s * 0.42, s * 0.52)
    path.lineTo(s * 0.58, s * 0.65)
    path.lineTo(s * 0.72, s * 0.48)
    path.lineTo(s - margin - 3, s - margin - 3)
    painter.drawPath(path)

    painter.end()
    return pixmap


class RestorationResultCard(QFrame):
    """Equal-width scientific card for Image Restoration results.

    Displays a neutral dashed-border placeholder with specific helper text
    when no image is available, and an aspect-ratio viewport with controls when loaded.
    """

    def __init__(self, title: str, helper_text: str):
        super().__init__()
        self.card_title = title
        self.helper_text = helper_text
        self.image = None
        self.zoom = 1.0
        self.fit_mode = True
        self._source_pixmap: QPixmap | None = None

        self.setObjectName("restorationResultCard")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(240)
        self.setMinimumWidth(190)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 8, 10, 8)
        main_layout.setSpacing(6)

        # 1. Header with title
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(2, 0, 2, 0)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("resultCardHeading")
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # Subtle separator line
        sep = QFrame()
        sep.setObjectName("cardSeparator")
        sep.setFixedHeight(1)
        main_layout.addWidget(sep)

        # 2. Body container: holds either placeholder or active image view
        self.body_container = QWidget()
        body_layout = QVBoxLayout(self.body_container)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # --- A. Placeholder view (when image is None) ---
        self.placeholder_widget = QFrame()
        self.placeholder_widget.setObjectName("placeholderBox")
        placeholder_layout = QVBoxLayout(self.placeholder_widget)
        placeholder_layout.setContentsMargins(12, 16, 12, 16)
        placeholder_layout.setSpacing(6)
        placeholder_layout.setAlignment(Qt.AlignCenter)

        icon_label = QLabel()
        icon_label.setPixmap(_draw_placeholder_icon(36))
        icon_label.setAlignment(Qt.AlignCenter)
        placeholder_layout.addWidget(icon_label)

        status_text = QLabel("No image available")
        status_text.setObjectName("placeholderMainText")
        status_text.setAlignment(Qt.AlignCenter)
        placeholder_layout.addWidget(status_text)

        desc_text = QLabel(helper_text)
        desc_text.setObjectName("placeholderHelperText")
        desc_text.setAlignment(Qt.AlignCenter)
        desc_text.setWordWrap(True)
        placeholder_layout.addWidget(desc_text)

        body_layout.addWidget(self.placeholder_widget, 1)

        # --- B. Active Image Viewport (when image is present) ---
        self.viewport_container = QWidget()
        viewport_layout = QVBoxLayout(self.viewport_container)
        viewport_layout.setContentsMargins(0, 0, 0, 0)
        viewport_layout.setSpacing(8)

        self.image_label = QLabel()
        self.image_label.setObjectName("cardImageLabel")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("resultViewport")
        self.scroll.setSizeAdjustPolicy(QAbstractScrollArea.AdjustIgnored)
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setMinimumHeight(140)
        self.scroll.setWidget(self.image_label)
        self.scroll.viewport().installEventFilter(self)
        viewport_layout.addWidget(self.scroll, 1)

        # Toolbar controls
        toolbar = QWidget()
        toolbar.setObjectName("resultToolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(4)

        for text, tip, slot in (("−", "Zoom out", self.zoom_out), ("Fit", "Fit to card", self.fit)):
            btn = QPushButton(text)
            btn.setToolTip(tip)
            btn.setFixedHeight(26)
            btn.clicked.connect(slot)
            toolbar_layout.addWidget(btn)

        self.zoom_button = QPushButton("100%")
        self.zoom_button.setToolTip("Original scale")
        self.zoom_button.setFixedHeight(26)
        self.zoom_button.clicked.connect(self.reset_zoom)
        toolbar_layout.addWidget(self.zoom_button)

        for text, tip, slot in (("+", "Zoom in", self.zoom_in), ("Save", "Save result", self.save)):
            btn = QPushButton(text)
            btn.setToolTip(tip)
            btn.setFixedHeight(26)
            btn.clicked.connect(slot)
            toolbar_layout.addWidget(btn)

        viewport_layout.addWidget(toolbar)

        body_layout.addWidget(self.viewport_container, 1)
        self.viewport_container.hide()

        main_layout.addWidget(self.body_container, 1)

    def set_image(self, image):
        self.image = image
        self.fit_mode = True
        self.zoom = 1.0

        if image is None:
            self._source_pixmap = None
            self.viewport_container.hide()
            self.placeholder_widget.show()
        else:
            self._source_pixmap = QPixmap.fromImage(to_qimage(image))
            self.placeholder_widget.hide()
            self.viewport_container.show()
            self.render()

    def set_title(self, title: str):
        self.title_label.setText(title)

    def render(self):
        if self._source_pixmap is None or self._source_pixmap.isNull():
            return

        viewport_size = self.scroll.viewport().size()
        if viewport_size.width() <= 1 or viewport_size.height() <= 1:
            QTimer.singleShot(10, self.render)
            return

        if self.fit_mode:
            fit_scale = min(
                viewport_size.width() / self._source_pixmap.width(),
                viewport_size.height() / self._source_pixmap.height(),
            )
            scale = max(0.01, fit_scale * self.zoom)
        else:
            scale = self.zoom

        w = max(1, round(self._source_pixmap.width() * scale))
        h = max(1, round(self._source_pixmap.height() * scale))
        scaled_pixmap = self._source_pixmap.scaled(
            w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.image_label.setPixmap(scaled_pixmap)
        self.image_label.resize(scaled_pixmap.size())

    def zoom_in(self):
        self.zoom = min(8.0, self._current_scale() * 1.25)
        self.fit_mode = False
        self.render()

    def zoom_out(self):
        self.zoom = max(0.05, self._current_scale() / 1.25)
        self.fit_mode = False
        self.render()

    def reset_zoom(self):
        self.zoom = 1.0
        self.fit_mode = False
        self.render()

    def fit(self):
        self.zoom = 1.0
        self.fit_mode = True
        self.render()

    def _current_scale(self) -> float:
        if not self.fit_mode or self._source_pixmap is None:
            return self.zoom
        viewport_size = self.scroll.viewport().size()
        if viewport_size.width() <= 1 or viewport_size.height() <= 1:
            return self.zoom
        fit_scale = min(
            viewport_size.width() / self._source_pixmap.width(),
            viewport_size.height() / self._source_pixmap.height(),
        )
        return fit_scale * self.zoom

    def save(self):
        if self.image is None:
            return
        clean_name = self.card_title.lower().replace(" ", "_").replace("/", "_")
        path, _ = QFileDialog.getSaveFileName(
            self,
            f"Save {self.card_title}",
            f"{clean_name}.png",
            "PNG (*.png);;JPEG (*.jpg);;TIFF (*.tiff)",
        )
        if path:
            if not save_image(path, self.image):
                QMessageBox.warning(self, "Save failed", "The image could not be saved.")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.fit_mode and self.image is not None:
            QTimer.singleShot(0, self.render)

    def eventFilter(self, watched, event):
        if watched is self.scroll.viewport() and event.type() == QEvent.Resize and self.fit_mode:
            if self.image is not None:
                QTimer.singleShot(0, self.render)
        return super().eventFilter(watched, event)
