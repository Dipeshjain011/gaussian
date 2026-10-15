from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from .widgets import Card


class ProjectInfoPage(QWidget):
    """In-application documentation for the dashboard documentation action."""

    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        outer.addWidget(scroll)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(34, 28, 34, 28)
        layout.setSpacing(16)
        scroll.setWidget(content)
        title = QLabel("Project Information & Documentation")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        for heading, text in (
            ("Gaussian Blur Restoration", "Synthetic mode creates a known Gaussian PSF degradation and retains the sharp reference for MSE, PSNR, and SSIM. Real-image mode treats the selected file as the blurred observation; it has no sharp reference and results depend on the assumed PSF."),
            ("Restoration workflow", "Choose an image, select synthetic or real blurred mode, set the assumed Gaussian parameters, then run inverse or Wiener restoration. Use Frequency Analysis, Restoration Comparison, Experiments, and Export Results for supporting views."),
            ("DIP toolkit", "The sidebar categories open independent workspaces. Each available operation keeps its own controls and output panel. Pages awaiting an algorithm report that status when an operation is applied."),
        ):
            card = Card(heading)
            label = QLabel(text)
            label.setWordWrap(True)
            label.setObjectName("muted")
            card.layout.addWidget(label)
            layout.addWidget(card)
        layout.addStretch()
