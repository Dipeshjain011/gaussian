from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class DashboardPage(QWidget):
    start_requested = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(52, 52, 52, 52)
        layout.setSpacing(18)
        title = QLabel("DIP Studio\nDigital Image Processing Laboratory")
        title.setObjectName("heroTitle")
        subtitle = QLabel("TRADITIONAL DIGITAL IMAGE PROCESSING WORKSPACE")
        subtitle.setObjectName("heroSubtitle")
        explanation = QLabel(
            "Explore independent image processing tools alongside the main research module: Gaussian blur removal "
            "using frequency-domain restoration. Each toolkit operation has a dedicated workspace and controls."
        )
        explanation.setWordWrap(True)
        explanation.setMaximumWidth(850)
        flow = QLabel("IMAGE  →  GAUSSIAN BLUR  →  FFT  →  H(u,v)  →  INVERSE / WIENER  →  IFFT  →  COMPARISON")
        flow.setObjectName("flowLabel")
        flow.setWordWrap(True)
        button = QPushButton("Open Gaussian Blur Restoration")
        button.setObjectName("primaryButton")
        button.setFixedWidth(250)
        button.clicked.connect(self.start_requested)
        tags = QLabel("DFT / FFT     •     Traditional DIP     •     Inverse Filtering     •     Wiener Filtering")
        tags.setObjectName("muted")
        layout.addStretch()
        layout.addWidget(subtitle)
        layout.addWidget(title)
        layout.addWidget(explanation)
        layout.addSpacing(20)
        layout.addWidget(flow)
        layout.addWidget(button)
        layout.addWidget(tags)
        layout.addStretch(2)
