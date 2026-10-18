"""Scientific theory dialog for Frequency Domain Analysis and Filtering."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .ui_icons import create_book_pixmap


class FrequencyTheoryDialog(QDialog):
    """Scientific modal dialog presenting frequency-domain theory, formulas, and concepts."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Frequency Domain Analysis & Filtering Theory")
        self.resize(780, 640)
        self.setMinimumSize(600, 480)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(12)

        # Dialog header
        header = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(create_book_pixmap(22, "#2563eb"))
        header.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        dlg_title = QLabel("Frequency Domain Analysis & Filtering Theory")
        dlg_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a;")
        dlg_sub = QLabel("Theoretical foundation of the 2D Discrete Fourier Transform, degradation models, and restoration filters.")
        dlg_sub.setStyleSheet("font-size: 11.5px; color: #64748b;")
        title_col.addWidget(dlg_title)
        title_col.addWidget(dlg_sub)
        header.addLayout(title_col, 1)

        main_layout.addLayout(header)

        # Scrollable content area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 4, 12, 4)
        content_layout.setSpacing(14)

        # Section 1: 2D Discrete Fourier Transform
        content_layout.addWidget(
            self._create_section(
                "1. 2D Discrete Fourier Transform (DFT)",
                "The 2D DFT transforms a spatial image f(x, y) of size M × N into its frequency components F(u, v):",
                "F(u, v) = ∑_{x=0}^{M-1} ∑_{y=0}^{N-1} f(x, y) · exp[-j 2π (ux/M + vy/N)]\n\n"
                "f(x, y) = (1 / MN) · ∑_{u=0}^{M-1} ∑_{v=0}^{N-1} F(u, v) · exp[j 2π (ux/M + vy/N)]",
                "• Coordinates (u, v) represent horizontal and vertical spatial frequencies (cycles per pixel).\n"
                "• Zero-Frequency Centering (fftshift): Raw DFT positions the zero-frequency DC component at (0, 0) (top-left). Multiplying f(x, y) by (-1)^(x+y) shifts the DC term to the center (M/2, N/2), aligning low frequencies at the center and high frequencies toward the boundaries.",
            )
        )

        # Section 2: Fourier Spectrum & Logarithmic Scaling
        content_layout.addWidget(
            self._create_section(
                "2. Fourier Magnitude Spectrum & Log Scaling",
                "The Fourier spectrum |F(u, v)| represents the energy distribution across frequencies:",
                "|F(u, v)| = √[ R²(u, v) + I²(u, v) ]\n\n"
                "S_log(u, v) = log( 1 + |F(u, v)| )",
                "• High Dynamic Range: The DC term often exceeds high-frequency harmonics by 5 to 6 orders of magnitude (10⁵ : 1). Without compression, high-frequency details appear completely black on standard displays.\n"
                "• Logarithmic Compression: The function log(1 + |F|) non-linearly compresses the dynamic range, illuminating subtle high-frequency edge textures and diffraction patterns.",
            )
        )

        # Section 3: Convolution Theorem & Degradation Model
        content_layout.addWidget(
            self._create_section(
                "3. Convolution Theorem & Degradation Formulation",
                "In the spatial domain, image blur is modeled as 2D convolution with a Point Spread Function (PSF) h(x, y):",
                "Spatial Model:   g(x, y) = h(x, y) * f(x, y) + n(x, y)\n\n"
                "Frequency Model: G(u, v) = H(u, v) · F(u, v) + N(u, v)",
                "• By the 2D Convolution Theorem, spatial convolution maps to point-wise complex multiplication in the frequency domain.\n"
                "• H(u, v) is the Optical Transfer Function (OTF), representing the Fourier transform of the blur PSF h(x, y).\n"
                "• N(u, v) is the frequency spectrum of additive random sensor noise n(x, y).",
            )
        )

        # Section 4: Filter Transfer Functions H(u, v)
        content_layout.addWidget(
            self._create_section(
                "4. Frequency Filter Transfer Functions",
                "Filters modify frequency components based on Euclidean distance D(u, v) from the spectrum center (M/2, N/2):",
                "D(u, v) = √[ (u - M/2)² + (v - N/2)² ]\n\n"
                "Gaussian Low-Pass:     H_GLPF(u, v) = exp[ -D²(u, v) / (2 D₀²) ]\n"
                "Butterworth (order n): H_BLPF(u, v) = 1 / [ 1 + (D(u, v) / D₀)^(2n) ]\n"
                "Gaussian High-Pass:    H_GHPF(u, v) = 1 - H_GLPF(u, v)",
                "• Cutoff Frequency D₀: Controls the radial bandwidth where the transfer function drops to 1/√e (≈ 0.607) for Gaussian, or 0.5 for Butterworth.\n"
                "• Smooth Roll-off: Unlike Ideal filters which produce severe ringing (Gibbs phenomenon) due to sinc oscillations, Gaussian filters have smooth exponential roll-off with zero ringing.",
            )
        )

        # Section 5: Restoration Filters (Inverse vs Wiener)
        content_layout.addWidget(
            self._create_section(
                "5. Frequency-Domain Restoration Filters",
                "Restoration techniques seek an estimate F̂(u, v) of the original uncorrupted spectrum F(u, v):",
                "Inverse Filter:  F̂_inv(u, v) = G(u, v) / H(u, v) = F(u, v) + N(u, v) / H(u, v)\n\n"
                "Wiener Filter:   W(u, v) = H*(u, v) / [ |H(u, v)|² + K ]\n"
                "                 F̂_wiener(u, v) = W(u, v) · G(u, v)",
                "• Inverse Filter Instability: As D(u, v) increases, H(u, v) decays rapidly toward zero. Dividing noise N(u, v) by tiny H values massively amplifies high-frequency noise, destroying the restored image.\n"
                "• Wiener Filter (MMSE): Balances exact inversion where signal-to-noise ratio is high (|H|² ≫ K) with controlled suppression where noise dominates (|H|² ≪ K), ensuring stable and optimal restoration.",
            )
        )

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll, 1)

        # Footer button
        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("theoryCloseBtn")
        close_btn.setMinimumWidth(90)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        main_layout.addLayout(footer)

        self.setStyleSheet("""
            QDialog {
                background: #f8fafc;
            }
            QPushButton#theoryCloseBtn {
                background: #2563eb;
                color: #ffffff;
                font-weight: 600;
                font-size: 11.5px;
                border: 1px solid #1d4ed8;
                border-radius: 6px;
                padding: 6px 14px;
            }
            QPushButton#theoryCloseBtn:hover {
                background: #1d4ed8;
            }
        """)

    def _create_section(self, title: str, subtitle: str, equation_text: str, notes: str) -> QFrame:
        """Construct a clean, scientific explanation card with formatted equations."""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(6)

        t_lbl = QLabel(title)
        t_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #1e3a8a;")
        card_layout.addWidget(t_lbl)

        sub_lbl = QLabel(subtitle)
        sub_lbl.setStyleSheet("font-size: 11px; color: #475569;")
        sub_lbl.setWordWrap(True)
        card_layout.addWidget(sub_lbl)

        eq_frame = QFrame()
        eq_frame.setStyleSheet("""
            QFrame {
                background: #f1f5f9;
                border: 1px solid #cbd5e1;
                border-left: 3px solid #2563eb;
                border-radius: 4px;
            }
        """)
        eq_layout = QVBoxLayout(eq_frame)
        eq_layout.setContentsMargins(10, 8, 10, 8)
        eq_lbl = QLabel(equation_text)
        eq_lbl.setStyleSheet("font-family: 'Consolas', 'Courier New', monospace; font-size: 11px; font-weight: 600; color: #0f172a;")
        eq_layout.addWidget(eq_lbl)
        card_layout.addWidget(eq_frame)

        notes_lbl = QLabel(notes)
        notes_lbl.setStyleSheet("font-size: 11px; color: #334155; line-height: 1.4;")
        notes_lbl.setWordWrap(True)
        card_layout.addWidget(notes_lbl)

        return card
