from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

from image_processing.dashboard_examples import build_dashboard_examples
from utils.image_utils import to_qimage


class PreviewTile(QFrame):
    def __init__(self, title: str):
        super().__init__(); self._pixmap = None; self.setObjectName("dashboardPreviewTile")
        layout = QVBoxLayout(self); layout.setContentsMargins(8, 8, 8, 8); layout.setSpacing(5)
        heading = QLabel(title); heading.setObjectName("dashboardPreviewTitle"); heading.setAlignment(Qt.AlignCenter); layout.addWidget(heading)
        self.label = QLabel(); self.label.setObjectName("dashboardPreviewImage"); self.label.setAlignment(Qt.AlignCenter); self.label.setWordWrap(True); self.label.setMinimumHeight(108); self.label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding); layout.addWidget(self.label, 1)

    def set_image(self, image, placeholder: str):
        self._pixmap = None if image is None else QPixmap.fromImage(to_qimage(image)); self.label.setText(placeholder if image is None else ""); self.render()

    def render(self):
        self.label.setPixmap(QPixmap() if self._pixmap is None else self._pixmap.scaled(self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event): super().resizeEvent(event); self.render()


class ToolCard(QFrame):
    clicked = Signal()

    def __init__(self, title: str, description: str):
        super().__init__(); self.setObjectName("toolCard"); self.setCursor(Qt.PointingHandCursor); self.setMinimumHeight(138); self.setToolTip(f"Open {title}")
        layout = QHBoxLayout(self); layout.setContentsMargins(14, 14, 14, 14); layout.setSpacing(14)
        self.thumbnail = QLabel(); self.thumbnail.setObjectName("toolThumbnail"); self.thumbnail.setFixedSize(106, 106); self.thumbnail.setAlignment(Qt.AlignCenter); layout.addWidget(self.thumbnail)
        text = QVBoxLayout(); text.setSpacing(6)
        heading = QLabel(title); heading.setObjectName("toolCardTitle"); heading.setWordWrap(True)
        description_label = QLabel(description); description_label.setObjectName("toolCardDescription"); description_label.setWordWrap(True)
        text.addWidget(heading); text.addWidget(description_label); text.addStretch(); layout.addLayout(text, 1)
        arrow = QLabel("›"); arrow.setObjectName("toolCardArrow"); arrow.setAlignment(Qt.AlignCenter); arrow.setFixedSize(36, 36); layout.addWidget(arrow, 0, Qt.AlignBottom)

    def set_thumbnail(self, image):
        pixmap = QPixmap.fromImage(to_qimage(image))
        self.thumbnail.setPixmap(pixmap.scaled(self.thumbnail.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()): self.clicked.emit()
        super().mouseReleaseEvent(event)


class DashboardPage(QWidget):
    start_requested = Signal(); documentation_requested = Signal(); category_requested = Signal(str)
    _tools = (
        ("Basic Image Operations", "Basic Image Operations", "basic", "Resize, crop, rotate, flip, add, subtract and more."),
        ("Histogram Processing", "Histogram Processing", "histogram", "Histogram, equalization, CLAHE and analysis."),
        ("Image Enhancement", "Image Enhancement", "enhancement", "Brightness, contrast, sharpening and filters."),
        ("Edge Detection", "Edge Detection", "edges", "Sobel, Prewitt, Roberts, Laplacian, Canny and more."),
        ("Frequency-Domain Processing", "Frequency Domain Processing", "frequency", "DFT, spectrum, low-pass, high-pass and filters."),
        ("Color Image Processing", "Color Image Processing", "color", "RGB, HSV, channel separation and color enhancement."),
        ("Thresholding & Segmentation", "Thresholding & Segmentation", "threshold", "Global, adaptive, Otsu, K-means and region-based."),
        ("Transform Analysis", "Transform Analysis", "transform", "DCT, Walsh-Hadamard, Haar wavelet and more."),
        ("Texture Analysis", "Texture Analysis", "texture", "GLCM features, contrast, homogeneity, energy and more."),
    )

    def __init__(self, state):
        super().__init__(); self.state = state; self.examples = self._load_examples()
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(widgetResizable=True); scroll.setObjectName("dashboardScroll"); scroll.setFrameShape(QFrame.NoFrame); scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); outer.addWidget(scroll)
        content = QWidget(); content.setObjectName("dashboardContent"); scroll.setWidget(content)
        layout = QVBoxLayout(content); layout.setContentsMargins(26, 20, 26, 24); layout.setSpacing(16)

        hero = QGridLayout(); hero.setHorizontalSpacing(18); hero.setColumnStretch(0, 4); hero.setColumnStretch(1, 5)
        intro = QWidget(); intro_layout = QVBoxLayout(intro); intro_layout.setContentsMargins(4, 5, 0, 5); intro_layout.setSpacing(8)
        title = QLabel("DIP Studio"); title.setObjectName("dashboardTitle")
        subtitle = QLabel("Digital Image Processing Laboratory"); subtitle.setObjectName("dashboardSubtitle")
        description = QLabel("Explore a collection of digital image processing tools with a dedicated research module for Gaussian blur removal using frequency-domain restoration."); description.setObjectName("dashboardDescription"); description.setWordWrap(True)
        buttons = QHBoxLayout(); buttons.setSpacing(12)
        self.restore_button = QPushButton("▶  Open Gaussian Blur Restoration"); self.restore_button.setObjectName("primaryButton")
        self.docs_button = QPushButton("▧  View Documentation"); self.docs_button.setObjectName("secondaryButton")
        buttons.addWidget(self.restore_button); buttons.addWidget(self.docs_button); buttons.addStretch()
        for item in (title, subtitle, description): intro_layout.addWidget(item)
        intro_layout.addSpacing(5); intro_layout.addLayout(buttons); hero.addWidget(intro, 0, 0)

        preview = QFrame(); preview.setObjectName("restorationPreview")
        preview_layout = QVBoxLayout(preview); preview_layout.setContentsMargins(13, 11, 13, 13); preview_layout.setSpacing(8)
        preview_title = QLabel("Gaussian Blur Restoration (Example)"); preview_title.setObjectName("restorationPreviewTitle")
        self.preview_grid = QGridLayout(); self.preview_grid.setSpacing(8)
        self.previews = (PreviewTile("Original Image"), PreviewTile("Blurred Image"), PreviewTile("Inverse Filter Result"), PreviewTile("Wiener Filter Result"))
        preview_layout.addWidget(preview_title); preview_layout.addLayout(self.preview_grid); hero.addWidget(preview, 0, 1); layout.addLayout(hero)

        section = QLabel("Explore DIP Tools"); section.setObjectName("dashboardSectionTitle"); layout.addWidget(section)
        self.tool_container = QWidget(); self.tool_grid = QGridLayout(self.tool_container); self.tool_grid.setContentsMargins(0, 0, 0, 0); self.tool_grid.setSpacing(10); self.tool_cards = []
        for category, name, thumbnail, description in self._tools:
            card = ToolCard(name, description)
            if thumbnail in self.examples: card.set_thumbnail(self.examples[thumbnail])
            card.clicked.connect(lambda category=category: self.category_requested.emit(category)); self.tool_cards.append(card)
        layout.addWidget(self.tool_container)

        goal = QFrame(); goal.setObjectName("projectGoal"); goal_layout = QHBoxLayout(goal); goal_layout.setContentsMargins(16, 12, 16, 12)
        goal_icon = QLabel("💡"); goal_icon.setObjectName("goalIcon")
        goal_text = QLabel("<b>Project Goal</b><br>Gaussian blur removal using frequency-domain restoration, along with 20+ traditional image processing tools in a single, easy-to-use application."); goal_text.setObjectName("goalText"); goal_text.setWordWrap(True)
        goal_layout.addWidget(goal_icon); goal_layout.addWidget(goal_text, 1); layout.addWidget(goal)
        self.restore_button.clicked.connect(self.start_requested); self.docs_button.clicked.connect(self.documentation_requested); state.changed.connect(self.refresh)
        self.refresh(); self._layout_tool_cards(); self._layout_preview_tiles()

    def _layout_tool_cards(self):
        columns = 3 if self.width() >= 1100 else 2 if self.width() >= 720 else 1
        while self.tool_grid.count(): self.tool_grid.takeAt(0)
        for index, card in enumerate(self.tool_cards): self.tool_grid.addWidget(card, index // columns, index % columns)
        for column in range(columns): self.tool_grid.setColumnStretch(column, 1)

    def _layout_preview_tiles(self):
        columns = 4 if self.width() >= 1000 else 2
        while self.preview_grid.count(): self.preview_grid.takeAt(0)
        for index, tile in enumerate(self.previews): self.preview_grid.addWidget(tile, index // columns, index % columns)
        for column in range(columns): self.preview_grid.setColumnStretch(column, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event); self._layout_tool_cards(); self._layout_preview_tiles()

    def refresh(self):
        data = self.state.data
        current = (data.original, data.degraded, data.inverse, data.wiener)
        examples = ("original", "blurred", "inverse", "wiener")
        for tile, image, key in zip(self.previews, current, examples): tile.set_image(image if image is not None else self.examples.get(key), "Example image unavailable")

    @staticmethod
    def _load_examples():
        asset = Path(__file__).resolve().parents[1] / "assets" / "flower-reference.png"
        try: return build_dashboard_examples(asset) if asset.is_file() else {}
        except Exception: return {}
