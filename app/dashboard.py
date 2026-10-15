"""DIP Studio Modern Laboratory Dashboard Page.
Implements the redesigned horizontal dashboard with Welcome Hero Card,
2x2 Gaussian Blur Restoration Preview, and 6 Colorful Explore DIP Tool Cards.
"""
from __future__ import annotations

from pathlib import Path
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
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
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from image_processing.dashboard_examples import build_dashboard_examples
from utils.image_utils import to_qimage
from .ui_icons import (
    HeroIllustrationWidget,
    create_circular_arrow_pixmap,
    create_refresh_icon,
    create_theme_tool_icon,
)


class GradientTitleLabel(QLabel):
    """Custom label painting the 'DIP Studio' heading with an electric blue-to-purple gradient."""

    def __init__(self, text: str = "DIP Studio", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setObjectName("dashboardTitle")
        self.setFont(QFont("Segoe UI", 28, QFont.ExtraBold))
        self.setMinimumHeight(36)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setFont(self.font())

        # High-contrast gradient from deep royal blue to electric blue to purple
        gradient = QLinearGradient(0, 0, self.width() * 0.6, 0)
        gradient.setColorAt(0.0, QColor("#1e3a8a"))
        gradient.setColorAt(0.45, QColor("#2563eb"))
        gradient.setColorAt(1.0, QColor("#7c3aed"))

        painter.setPen(QPen(QBrush(gradient), 0))
        painter.drawText(self.rect(), Qt.AlignLeft | Qt.AlignVCenter, self.text())
        painter.end()


class RestorationPreviewTile(QFrame):
    """Clean rounded preview tile with header label and aspect-ratio image display."""

    def __init__(self, title: str):
        super().__init__()
        self._pixmap: QPixmap | None = None
        self.setObjectName("dashboardPreviewTile")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 4, 5, 4)
        layout.setSpacing(3)

        # Header badge/label
        self.heading = QLabel(title)
        self.heading.setObjectName("dashboardPreviewTitle")
        self.heading.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.heading)

        # Image viewport with fixed height to prevent vertical explosion
        self.image_label = QLabel()
        self.image_label.setObjectName("dashboardPreviewImage")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setWordWrap(True)
        self.image_label.setFixedHeight(94)
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout.addWidget(self.image_label)

    def set_image(self, image, placeholder: str = "Loading..."):
        self._pixmap = None if image is None else QPixmap.fromImage(to_qimage(image))
        self.image_label.setText(placeholder if image is None else "")
        self.render()

    def render(self):
        if self._pixmap is None:
            self.image_label.setPixmap(QPixmap())
        else:
            scaled = self._pixmap.scaled(
                self.image_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.image_label.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.render()


class ToolCard(QFrame):
    """Horizontal DIP Tool card featuring themed icon, title, description, and circular arrow button."""
    clicked = Signal()

    def __init__(
        self,
        category: str,
        title: str,
        description: str,
        icon_key: str,
        theme_color: str,
        bg_tint: str,
    ):
        super().__init__()
        self.category = category
        self.theme_color = theme_color
        self.bg_tint = bg_tint
        self.setObjectName("toolCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(102)
        self.setMaximumHeight(112)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setToolTip(f"Open {title}")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 8, 8)
        layout.setSpacing(8)

        # 1. Left themed icon
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(36, 36)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setPixmap(create_theme_tool_icon(icon_key, theme_color, 36))
        layout.addWidget(self.icon_label, 0, Qt.AlignVCenter)

        # 2. Text layout (Title + description)
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("toolCardTitle")
        self.title_label.setFont(QFont("Segoe UI", 8.5, QFont.Bold))
        self.title_label.setWordWrap(True)
        self.title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        self.desc_label = QLabel(description)
        self.desc_label.setObjectName("toolCardDescription")
        self.desc_label.setFont(QFont("Segoe UI", 7.5))
        self.desc_label.setWordWrap(True)
        self.desc_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        text_layout.addStretch()
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.desc_label)
        text_layout.addStretch()
        layout.addLayout(text_layout, 1)

        # 3. Right circular arrow button
        self.arrow_label = QLabel()
        self.arrow_label.setFixedSize(26, 26)
        self.arrow_label.setAlignment(Qt.AlignCenter)
        self.arrow_label.setPixmap(create_circular_arrow_pixmap(theme_color, bg_tint, 26))
        layout.addWidget(self.arrow_label, 0, Qt.AlignVCenter)

        self._apply_style()

    def _apply_style(self, hovered: bool = False):
        if hovered:
            self.setStyleSheet(f"""
                QFrame#toolCard {{
                    background: {self.bg_tint};
                    border: 1px solid {self.theme_color};
                    border-radius: 12px;
                }}
            """)
        else:
            self.setStyleSheet("""
                QFrame#toolCard {
                    background: #ffffff;
                    border: 1px solid #e2e8f0;
                    border-radius: 12px;
                }
            """)

    def enterEvent(self, event):
        super().enterEvent(event)
        self._apply_style(hovered=True)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._apply_style(hovered=False)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class DashboardPage(QWidget):
    """Main horizontal dashboard combining Hero Card, Gaussian Blur Restoration Preview,

    and the 6-tool 'Explore DIP Tools' section.
    """
    start_requested = Signal()
    documentation_requested = Signal()
    category_requested = Signal(str)

    _TOOL_DEFINITIONS = (
        (
            "Basic Image Operations",
            "Basic Image Operations",
            "Resize, crop, rotate, flip, add, subtract and more.",
            "basic",
            "#2563eb",  # Blue
            "#eff6ff",
        ),
        (
            "Intensity Transformations",
            "Intensity Transformations",
            "Log, power-law, contrast stretching and more.",
            "intensity",
            "#ea580c",  # Orange
            "#fff7ed",
        ),
        (
            "Image Enhancement",
            "Image Enhancement",
            "Smoothing, sharpening and enhancement.",
            "enhancement",
            "#7c3aed",  # Purple
            "#f5f3ff",
        ),
        (
            "Histogram Processing",
            "Histogram Processing",
            "Histogram, equalization, CLAHE and analysis.",
            "histogram",
            "#059669",  # Green
            "#ecfdf5",
        ),
        (
            "Spatial Filtering",
            "Spatial Filtering",
            "Mean, Gaussian, median and custom filters.",
            "spatial",
            "#e11d48",  # Pink/Red
            "#fff1f2",
        ),
        (
            "Edge Detection",
            "Edge Detection",
            "Sobel, Prewitt, Canny and more.",
            "edges",
            "#0891b2",  # Cyan
            "#ecfeff",
        ),
    )

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.examples = self._load_examples()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Smooth scroll area for flexible window scaling
        scroll = QScrollArea(widgetResizable=True)
        scroll.setObjectName("dashboardScroll")
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        content = QWidget()
        content.setObjectName("dashboardContent")
        scroll.setWidget(content)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(18, 10, 18, 12)
        layout.setSpacing(10)

        # ==========================================
        # ROW 1: Hero Card (Left) + Restoration Preview (Right)
        # ==========================================
        first_row = QGridLayout()
        first_row.setHorizontalSpacing(14)
        first_row.setVerticalSpacing(10)
        first_row.setColumnStretch(0, 5)  # Hero card 55%
        first_row.setColumnStretch(1, 4)  # Preview card 45%

        # --- LEFT: Welcome Hero Card ---
        hero_card = QFrame()
        hero_card.setObjectName("heroCard")
        hero_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        hero_card_layout = QHBoxLayout(hero_card)
        hero_card_layout.setContentsMargins(18, 14, 14, 14)
        hero_card_layout.setSpacing(10)

        # Hero content (left side of card)
        hero_text_layout = QVBoxLayout()
        hero_text_layout.setSpacing(5)

        # "Welcome to" badge pill
        badge_container = QHBoxLayout()
        badge_container.setSpacing(0)
        welcome_badge = QLabel("  ✦ Welcome to  ")
        welcome_badge.setObjectName("welcomeBadge")
        badge_container.addWidget(welcome_badge)
        badge_container.addStretch()
        hero_text_layout.addLayout(badge_container)

        # Large gradient heading
        self.hero_title = GradientTitleLabel("DIP Studio")
        hero_text_layout.addWidget(self.hero_title)

        # Subtitle
        self.hero_subtitle = QLabel("Digital Image Processing Laboratory")
        self.hero_subtitle.setObjectName("heroSubtitle")
        hero_text_layout.addWidget(self.hero_subtitle)

        # Description
        self.hero_desc = QLabel(
            "Explore a collection of digital image processing tools with a dedicated "
            "research module for Gaussian blur removal using frequency-domain restoration "
            "and various image processing techniques."
        )
        self.hero_desc.setObjectName("heroDescription")
        self.hero_desc.setWordWrap(True)
        hero_text_layout.addWidget(self.hero_desc)

        hero_text_layout.addSpacing(6)

        # Action buttons
        button_row = QHBoxLayout()
        button_row.setSpacing(10)

        self.restore_button = QPushButton("▶  Open Gaussian Blur Restoration")
        self.restore_button.setObjectName("heroPrimaryBtn")
        self.restore_button.setCursor(Qt.PointingHandCursor)

        self.docs_button = QPushButton("📖  View Documentation")
        self.docs_button.setObjectName("heroSecondaryBtn")
        self.docs_button.setCursor(Qt.PointingHandCursor)

        button_row.addWidget(self.restore_button)
        button_row.addWidget(self.docs_button)
        button_row.addStretch()
        hero_text_layout.addLayout(button_row)

        hero_card_layout.addLayout(hero_text_layout, 1)

        # Hero decorative illustration (right side of card)
        self.hero_illustration = HeroIllustrationWidget()
        self.hero_illustration.setFixedSize(160, 150)
        hero_card_layout.addWidget(self.hero_illustration, 0, Qt.AlignVCenter)

        first_row.addWidget(hero_card, 0, 0)

        # --- RIGHT: Gaussian Blur Restoration Preview Card ---
        preview_card = QFrame()
        preview_card.setObjectName("restorationPreviewCard")
        preview_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        preview_card_layout = QVBoxLayout(preview_card)
        preview_card_layout.setContentsMargins(12, 10, 12, 10)
        preview_card_layout.setSpacing(6)

        # Header with title and circular refresh button
        preview_header = QHBoxLayout()
        preview_header.setSpacing(6)

        preview_title = QLabel("Gaussian Blur Restoration (Example)")
        preview_title.setObjectName("restorationPreviewTitle")
        preview_header.addWidget(preview_title, 1)

        self.refresh_btn = QPushButton()
        self.refresh_btn.setObjectName("previewRefreshBtn")
        self.refresh_btn.setFixedSize(26, 26)
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.setToolTip("Refresh restoration examples")
        self.refresh_btn.setIcon(QIcon(create_refresh_icon("#475569", 22)))
        self.refresh_btn.setIconSize(QSize(16, 16))
        preview_header.addWidget(self.refresh_btn)

        preview_card_layout.addLayout(preview_header)

        # 2x2 Grid of preview tiles
        self.preview_grid = QGridLayout()
        self.preview_grid.setSpacing(6)
        self.previews = (
            RestorationPreviewTile("Original Image"),
            RestorationPreviewTile("Blurred Image"),
            RestorationPreviewTile("Inverse Filter Result"),
            RestorationPreviewTile("Wiener Filter Result"),
        )
        self.preview_grid.addWidget(self.previews[0], 0, 0)
        self.preview_grid.addWidget(self.previews[1], 0, 1)
        self.preview_grid.addWidget(self.previews[2], 1, 0)
        self.preview_grid.addWidget(self.previews[3], 1, 1)
        self.preview_grid.setColumnStretch(0, 1)
        self.preview_grid.setColumnStretch(1, 1)

        preview_card_layout.addLayout(self.preview_grid)
        first_row.addWidget(preview_card, 0, 1)

        layout.addLayout(first_row)

        # ==========================================
        # ROW 2: Explore DIP Tools Section
        # ==========================================
        section_box = QVBoxLayout()
        section_box.setSpacing(3)

        section_title = QLabel("Explore DIP Tools")
        section_title.setObjectName("exploreSectionTitle")
        section_box.addWidget(section_title)

        # Blue underline accent
        underline = QFrame()
        underline.setObjectName("sectionUnderline")
        underline.setFixedHeight(3)
        underline.setFixedWidth(115)
        section_box.addWidget(underline)

        layout.addLayout(section_box)

        # 6 Horizontal Tool Cards
        self.tool_container = QWidget()
        self.tool_grid = QGridLayout(self.tool_container)
        self.tool_grid.setContentsMargins(0, 0, 0, 0)
        self.tool_grid.setSpacing(8)
        self.tool_cards: list[ToolCard] = []

        for category, name, desc, icon_key, color, bg in self._TOOL_DEFINITIONS:
            card = ToolCard(category, name, desc, icon_key, color, bg)
            card.clicked.connect(lambda c=category: self.category_requested.emit(c))
            self.tool_cards.append(card)

        layout.addWidget(self.tool_container)

        # Bottom project goal banner
        goal = QFrame()
        goal.setObjectName("projectGoalBanner")
        goal_layout = QHBoxLayout(goal)
        goal_layout.setContentsMargins(14, 7, 14, 7)
        goal_layout.setSpacing(10)

        goal_icon = QLabel("💡")
        goal_icon.setStyleSheet("font-size: 18px;")
        goal_layout.addWidget(goal_icon)

        goal_text = QLabel(
            "<b>Project Focus:</b> Frequency-domain Gaussian blur restoration utilizing Inverse and Wiener filtering, "
            "complemented by traditional DIP workflows including spatial filtering, morphological operations, "
            "and frequency spectrum analysis."
        )
        goal_text.setObjectName("goalText")
        goal_text.setWordWrap(True)
        goal_layout.addWidget(goal_text, 1)

        layout.addWidget(goal)

        # Wire actions
        self.restore_button.clicked.connect(self.start_requested)
        self.docs_button.clicked.connect(self.documentation_requested)
        self.refresh_btn.clicked.connect(self.refresh)
        self.state.changed.connect(self.refresh)

        # Initial render & layout
        self.refresh()
        self._layout_tool_cards()

    def _layout_tool_cards(self):
        """Responsive grid arrangement for the 6 DIP tool cards based on window width."""
        w = self.width()
        if w >= 1150:
            columns = 6  # Single horizontal row of 6 cards
        elif w >= 750:
            columns = 3  # 2 rows of 3 cards
        elif w >= 500:
            columns = 2  # 3 rows of 2 cards
        else:
            columns = 1  # 6 rows of 1 card

        while self.tool_grid.count():
            self.tool_grid.takeAt(0)

        for index, card in enumerate(self.tool_cards):
            r = index // columns
            c = index % columns
            self.tool_grid.addWidget(card, r, c)

        for column in range(columns):
            self.tool_grid.setColumnStretch(column, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout_tool_cards()

    def refresh(self):
        """Populate the 2x2 restoration comparison preview using genuine project data."""
        data = self.state.data
        current = (data.original, data.degraded, data.inverse, data.wiener)
        example_keys = ("original", "blurred", "inverse", "wiener")

        for tile, img, key in zip(self.previews, current, example_keys):
            source_img = img if img is not None else self.examples.get(key)
            tile.set_image(source_img, "Example image unavailable")

    @staticmethod
    def _load_examples() -> dict:
        asset = Path(__file__).resolve().parents[1] / "assets" / "flower-reference.png"
        try:
            return build_dashboard_examples(asset) if asset.is_file() else {}
        except Exception:
            return {}
