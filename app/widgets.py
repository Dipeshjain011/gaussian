from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QLabel,
    QAbstractScrollArea, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)


class Card(QFrame):
    def __init__(self, title: str = ""):
        super().__init__()
        self.setObjectName("card")
        self.layout = QVBoxLayout(self)
        if title:
            heading = QLabel(title)
            heading.setObjectName("cardTitle")
            self.layout.addWidget(heading)


class ImagePanel(Card):
    """Image comparison card with its own clipped, scrollable image viewport."""

    def __init__(self, title: str):
        super().__init__(title)
        self.image = None
        self.zoom = 1.0
        self.fit_mode = True
        self._source_pixmap = None
        self.layout.setContentsMargins(12, 10, 12, 10)
        self.layout.setSpacing(8)
        heading = self.layout.itemAt(0).widget()
        heading.setMinimumHeight(24)
        heading.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        self.label = QLabel("No image loaded")
        self.label.setObjectName("previewImage")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("background: #f4f7fb; color: #718096; border: none;")
        self.label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.scroll = QScrollArea()
        self.scroll.setObjectName("previewViewport")
        self.scroll.setSizeAdjustPolicy(QAbstractScrollArea.AdjustIgnored)
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setMinimumHeight(120)
        # The content label can be larger than the viewport at 100% zoom. Keep
        # that content size from becoming the preview card's minimum width.
        self.scroll.setMinimumWidth(0)
        self.scroll.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.scroll.setStyleSheet(
            "QScrollArea#previewViewport { background: #f4f7fb; border: 1px solid #e5eaf0; border-radius: 7px; }"
            "QScrollArea#previewViewport QWidget { background: #f4f7fb; }"
        )
        self.scroll.setWidget(self.label)
        self.layout.addWidget(self.scroll, 1)

        toolbar = QWidget()
        toolbar.setObjectName("imageToolbar")
        controls = QHBoxLayout(toolbar)
        controls.setContentsMargins(2, 2, 2, 2)
        controls.setSpacing(6)
        for text, tooltip, slot in (("−", "Zoom out", self.zoom_out), ("Fit", "Fit entire image", self.fit)):
            button = QPushButton(text)
            button.setToolTip(tooltip)
            button.setAccessibleName(tooltip)
            button.setMinimumSize(42, 30)
            button.clicked.connect(slot)
            controls.addWidget(button)
        self.zoom_button = QPushButton("100%")
        self.zoom_button.setToolTip("Display image at original pixel scale")
        self.zoom_button.setMinimumSize(54, 30)
        self.zoom_button.clicked.connect(self.reset_zoom)
        controls.addWidget(self.zoom_button)
        for text, tooltip, slot in (("+", "Zoom in", self.zoom_in), ("Save", "Save underlying image data", self.save)):
            button = QPushButton(text)
            button.setToolTip(tooltip)
            button.setAccessibleName(tooltip)
            button.setMinimumSize(42, 30)
            button.clicked.connect(slot)
            controls.addWidget(button)
        self.layout.addWidget(toolbar)
        self.setMinimumSize(220, 210)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.scroll.viewport().installEventFilter(self)
        self.render()

    def set_image(self, image):
        self.image = image
        self.fit_mode = True
        self.zoom = 1.0
        self.render()

    def render(self):
        if self.image is None:
            self._source_pixmap = None
            self.label.setPixmap(QPixmap())
            self.label.setText("No image loaded")
            self.label.resize(max(1, self.scroll.viewport().width()), max(1, self.scroll.viewport().height()))
            return

        from utils.image_utils import to_qimage
        self._source_pixmap = QPixmap.fromImage(to_qimage(self.image))
        if self.fit_mode:
            viewport = self.scroll.viewport().size()
            if viewport.width() <= 1 or viewport.height() <= 1:
                QTimer.singleShot(0, self.render)
                return
            fit_scale = min(viewport.width() / self._source_pixmap.width(), viewport.height() / self._source_pixmap.height())
            scale = max(.01, fit_scale * self.zoom)
        else:
            scale = self.zoom
        width = max(1, round(self._source_pixmap.width() * scale))
        height = max(1, round(self._source_pixmap.height() * scale))
        display = self._source_pixmap.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.label.setPixmap(display)
        self.label.setText("")
        self.label.resize(display.size())

    def zoom_in(self):
        self.zoom = min(8.0, self._current_scale() * 1.25)
        self.fit_mode = False
        self.render()

    def zoom_out(self):
        self.zoom = max(.05, self._current_scale() / 1.25)
        self.fit_mode = False
        self.render()

    def _current_scale(self):
        if not self.fit_mode or self._source_pixmap is None:
            return self.zoom
        viewport = self.scroll.viewport().size()
        if viewport.width() <= 1 or viewport.height() <= 1:
            return self.zoom
        fit_scale = min(viewport.width() / self._source_pixmap.width(), viewport.height() / self._source_pixmap.height())
        return fit_scale * self.zoom

    def reset_zoom(self):
        self.zoom = 1.0
        self.fit_mode = False
        self.render()

    def fit(self):
        self.zoom = 1.0
        self.fit_mode = True
        self.render()

    def save(self):
        if self.image is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save image", "image.png", "PNG (*.png);;JPEG (*.jpg);;TIFF (*.tiff)")
        if path:
            from utils.image_utils import save_image
            if not save_image(path, self.image):
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "Save failed", "The image could not be saved.")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.fit_mode:
            QTimer.singleShot(0, self.render)

    def eventFilter(self, watched, event):
        if watched is self.scroll.viewport() and event.type() == QEvent.Resize and self.fit_mode:
            QTimer.singleShot(0, self.render)
        return super().eventFilter(watched, event)
