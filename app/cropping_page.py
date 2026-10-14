"""Mouse-driven image cropping workspace."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget

from app.widgets import Card, ImagePanel
from image_processing.dip_operations import apply_operation
from image_processing.preprocessing import read_image
from utils.image_utils import save_image, to_qimage


class CropCanvas(QWidget):
    """Fits an image in a viewport and keeps the ROI in original-image pixels."""

    selection_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image: np.ndarray | None = None
        self._pixmap: QPixmap | None = None
        self.selection: QRectF | None = None
        self._drag_mode: str | None = None
        self._anchor = QPointF()
        self._start_selection: QRectF | None = None
        self.setMinimumSize(360, 300)
        self.setMouseTracking(True)
        self.setStyleSheet("background:#f4f7fb; border:1px solid #e5eaf0; border-radius:8px;")

    def set_image(self, image: np.ndarray | None) -> None:
        self.image = None if image is None else np.asarray(image).copy()
        self._pixmap = None if image is None else QPixmap.fromImage(to_qimage(image))
        self.selection = None
        self._drag_mode = None
        self.update()
        self.selection_changed.emit()

    def reset_selection(self) -> None:
        self.selection = None
        self._drag_mode = None
        self.update()
        self.selection_changed.emit()

    def fit_image(self) -> None:
        """The canvas is always fit-to-view; repaint after a layout change."""
        self.update()

    def image_display_rect(self) -> QRectF:
        if self._pixmap is None or self._pixmap.isNull() or self.width() < 1 or self.height() < 1:
            return QRectF()
        scale = min(self.width() / self._pixmap.width(), self.height() / self._pixmap.height())
        width, height = self._pixmap.width() * scale, self._pixmap.height() * scale
        return QRectF((self.width() - width) / 2, (self.height() - height) / 2, width, height)

    def _to_image_point(self, point: QPointF, clip: bool = False) -> QPointF | None:
        if self.image is None:
            return None
        rect = self.image_display_rect()
        if rect.isEmpty() or (not clip and not rect.contains(point)):
            return None
        x = min(max(point.x(), rect.left()), rect.right())
        y = min(max(point.y(), rect.top()), rect.bottom())
        return QPointF((x - rect.left()) * self.image.shape[1] / rect.width(),
                       (y - rect.top()) * self.image.shape[0] / rect.height())

    def selection_bounds(self) -> tuple[int, int, int, int] | None:
        if self.image is None or self.selection is None:
            return None
        roi = self.selection.normalized().intersected(QRectF(0, 0, self.image.shape[1], self.image.shape[0]))
        left, top = int(np.floor(roi.left())), int(np.floor(roi.top()))
        right, bottom = int(np.ceil(roi.right())), int(np.ceil(roi.bottom()))
        left, top = max(0, left), max(0, top)
        right, bottom = min(self.image.shape[1], right), min(self.image.shape[0], bottom)
        if right <= left or bottom <= top:
            return None
        return left, top, right - left, bottom - top

    def _selection_display_rect(self) -> QRectF:
        if self.selection is None or self.image is None:
            return QRectF()
        view = self.image_display_rect()
        roi = self.selection.normalized()
        return QRectF(view.left() + roi.left() * view.width() / self.image.shape[1],
                      view.top() + roi.top() * view.height() / self.image.shape[0],
                      roi.width() * view.width() / self.image.shape[1],
                      roi.height() * view.height() / self.image.shape[0])

    def _hit_test(self, point: QPointF) -> str | None:
        rect = self._selection_display_rect()
        if rect.isEmpty():
            return None
        margin = 9.0
        corners = {"top_left": rect.topLeft(), "top_right": rect.topRight(),
                   "bottom_left": rect.bottomLeft(), "bottom_right": rect.bottomRight()}
        for name, corner in corners.items():
            if abs(point.x() - corner.x()) <= margin and abs(point.y() - corner.y()) <= margin:
                return name
        if rect.contains(point):
            if abs(point.x() - rect.left()) <= margin: return "left"
            if abs(point.x() - rect.right()) <= margin: return "right"
            if abs(point.y() - rect.top()) <= margin: return "top"
            if abs(point.y() - rect.bottom()) <= margin: return "bottom"
            return "move"
        return None

    def _clamp_roi(self, roi: QRectF) -> QRectF:
        if self.image is None:
            return roi
        bounds = QRectF(0, 0, self.image.shape[1], self.image.shape[0])
        return roi.normalized().intersected(bounds)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton or self.image is None:
            return
        point = self._to_image_point(event.position())
        if point is None:
            return
        self._drag_mode = self._hit_test(event.position()) or "new"
        self._anchor = point
        self._start_selection = QRectF(self.selection) if self.selection is not None else None
        if self._drag_mode == "new":
            self.selection = QRectF(point, point)
        event.accept()

    def mouseMoveEvent(self, event):
        if self.image is None:
            return
        if self._drag_mode is None:
            self._update_cursor(self._hit_test(event.position()))
            return
        point = self._to_image_point(event.position(), clip=True)
        if point is None:
            return
        if self._drag_mode == "new":
            self.selection = QRectF(self._anchor, point).normalized()
        elif self._drag_mode == "move" and self._start_selection is not None:
            delta = point - self._anchor
            start = self._start_selection.normalized()
            x = min(max(0.0, start.x() + delta.x()), self.image.shape[1] - start.width())
            y = min(max(0.0, start.y() + delta.y()), self.image.shape[0] - start.height())
            self.selection = QRectF(x, y, start.width(), start.height())
        elif self._start_selection is not None:
            start = self._start_selection.normalized()
            left, right, top, bottom = start.left(), start.right(), start.top(), start.bottom()
            mode = self._drag_mode
            if "left" in mode or mode == "left": left = point.x()
            if "right" in mode or mode == "right": right = point.x()
            if "top" in mode or mode == "top": top = point.y()
            if "bottom" in mode or mode == "bottom": bottom = point.y()
            self.selection = self._clamp_roi(QRectF(QPointF(left, top), QPointF(right, bottom)))
        self.update()
        self.selection_changed.emit()
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._drag_mode is not None:
            self._drag_mode = None
            self._start_selection = None
            self.selection = self._clamp_roi(self.selection) if self.selection is not None else None
            self.update()
            self.selection_changed.emit()
            event.accept()

    def _update_cursor(self, mode: str | None) -> None:
        cursor = Qt.CrossCursor
        if mode == "move": cursor = Qt.SizeAllCursor
        elif mode in ("left", "right"): cursor = Qt.SizeHorCursor
        elif mode in ("top", "bottom"): cursor = Qt.SizeVerCursor
        elif mode in ("top_left", "bottom_right"): cursor = Qt.SizeFDiagCursor
        elif mode in ("top_right", "bottom_left"): cursor = Qt.SizeBDiagCursor
        self.setCursor(QCursor(cursor))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor("#f4f7fb"))
        if self._pixmap is None:
            painter.setPen(QColor("#718096"))
            painter.drawText(self.rect(), Qt.AlignCenter, "Load an image, then drag to select a crop area")
            return
        display = self.image_display_rect()
        painter.drawPixmap(display.toRect(), self._pixmap)
        selected = self._selection_display_rect()
        if not selected.isEmpty():
            shade = QColor(15, 23, 42, 135)
            painter.fillRect(QRectF(display.left(), display.top(), display.width(), max(0.0, selected.top() - display.top())), shade)
            painter.fillRect(QRectF(display.left(), selected.bottom(), display.width(), max(0.0, display.bottom() - selected.bottom())), shade)
            painter.fillRect(QRectF(display.left(), selected.top(), max(0.0, selected.left() - display.left()), selected.height()), shade)
            painter.fillRect(QRectF(selected.right(), selected.top(), max(0.0, display.right() - selected.right()), selected.height()), shade)
            painter.setPen(QPen(QColor("#2563eb"), 2))
            painter.drawRect(selected)
            painter.setBrush(QColor("#ffffff")); painter.setPen(QPen(QColor("#2563eb"), 1))
            for point in (selected.topLeft(), selected.topRight(), selected.bottomLeft(), selected.bottomRight()):
                painter.drawRect(QRectF(point.x() - 4, point.y() - 4, 8, 8))


class CroppingPage(QWidget):
    """Dedicated page for visual ROI selection and cropping."""

    def __init__(self, feature):
        super().__init__()
        self.feature = feature
        self.source: np.ndarray | None = None
        self.output: np.ndarray | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(12)
        title = QLabel("Image Cropping and ROI"); title.setObjectName("pageTitle"); layout.addWidget(title)
        description = QLabel("Load an image and drag directly on the preview to select a crop region. Drag inside the selection to move it, or drag an edge or corner to resize it.")
        description.setWordWrap(True); description.setObjectName("muted"); layout.addWidget(description)
        controls = Card("Crop controls")
        buttons = QHBoxLayout()
        self.load_button = QPushButton("Load Image")
        self.crop_button = QPushButton("Crop Image"); self.crop_button.setObjectName("primaryButton")
        self.reset_button = QPushButton("Reset Selection")
        self.fit_button = QPushButton("Fit Image")
        self.save_button = QPushButton("Save Cropped Image"); self.save_button.setEnabled(False)
        for button in (self.load_button, self.crop_button, self.reset_button, self.fit_button, self.save_button): buttons.addWidget(button)
        controls.layout.addLayout(buttons)
        self.info = QLabel("No image loaded"); self.info.setObjectName("muted"); self.info.setWordWrap(True); controls.layout.addWidget(self.info)
        layout.addWidget(controls)
        work = QHBoxLayout(); work.setSpacing(12)
        input_card = Card("Interactive image selection")
        self.canvas = CropCanvas(); input_card.layout.addWidget(self.canvas, 1)
        self.output_panel = ImagePanel("Cropped output")
        work.addWidget(input_card, 3); work.addWidget(self.output_panel, 2); layout.addLayout(work, 1)
        self.status = QLabel("Load an image, then drag across it to select a crop area."); self.status.setObjectName("muted"); layout.addWidget(self.status)
        self.load_button.clicked.connect(self.load_image)
        self.crop_button.clicked.connect(self.crop_image)
        self.reset_button.clicked.connect(self.reset_selection)
        self.fit_button.clicked.connect(self.canvas.fit_image)
        self.save_button.clicked.connect(self.save_result)
        self.canvas.selection_changed.connect(self.update_selection_status)

    def load_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load image", "", "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if not path:
            return
        try:
            self.source = read_image(path)
            self.output = None
            self.canvas.set_image(self.source)
            self.output_panel.set_image(None)
            self.save_button.setEnabled(False)
            kind = "color" if self.source.ndim == 3 else "grayscale"
            self.info.setText(f"{Path(path).name} · {self.source.shape[1]} × {self.source.shape[0]} · {kind}")
            self.status.setText("Drag across the image to select the crop area.")
        except Exception as exc:
            QMessageBox.warning(self, "Image could not be loaded", str(exc))

    def update_selection_status(self):
        bounds = self.canvas.selection_bounds()
        if bounds is None:
            if self.source is not None: self.status.setText("Drag across the image to select a non-empty crop area.")
            return
        _, _, width, height = bounds
        self.status.setText(f"Selection: {width} × {height} pixels. Drag inside to move it, or drag its border to resize it.")

    def crop_image(self):
        if self.source is None:
            QMessageBox.information(self, "Image required", "Load an image first.")
            return
        bounds = self.canvas.selection_bounds()
        if bounds is None:
            QMessageBox.information(self, "Selection required", "Drag across the image to select a non-empty crop area.")
            return
        x, y, width, height = bounds
        try:
            self.output = apply_operation(self.feature.title, self.source, {"x": x, "y": y, "width": width, "height": height})
            self.output_panel.set_image(self.output)
            self.save_button.setEnabled(True)
            self.status.setText(f"Cropped {self.source.shape[1]} × {self.source.shape[0]} image to {self.output.shape[1]} × {self.output.shape[0]} pixels.")
        except Exception as exc:
            QMessageBox.warning(self, "Cropping failed", str(exc))

    def reset_selection(self):
        self.canvas.reset_selection()
        if self.source is not None: self.status.setText("Selection cleared. Drag across the image to choose a new crop area.")

    def save_result(self):
        if self.output is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save cropped image", "cropped.png", "PNG (*.png);;JPEG (*.jpg);;TIFF (*.tiff)")
        if path and not save_image(path, self.output):
            QMessageBox.warning(self, "Save failed", "The cropped image could not be saved.")
