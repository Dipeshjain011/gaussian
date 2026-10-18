"""DIP Studio — Frequency Analysis Dashboard.

A scientific desktop workspace for analyzing images in the frequency domain,
evaluating 2D DFT spectra, filter transfer functions H(u,v), and restoration responses.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
import numpy as np

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from image_processing.frequency_domain import compute_spectrum
from image_processing.preprocessing import read_image
from utils.image_utils import to_qimage
from utils.thread_utils import TaskController
from workers.restoration_worker import frequency_task
from .comparison_gallery_card import ComparisonGalleryCard
from .frequency_theory_dialog import FrequencyTheoryDialog
from .ui_icons import (
    create_book_pixmap,
    create_gear_pixmap,
    create_lightbulb_pixmap,
    create_math_pixmap,
    create_play_pixmap,
)

logger = logging.getLogger(__name__)


def validate_frequency_response(response: object, expected_shape: tuple[int, int]) -> tuple[bool, str]:
    """Validate a frequency response array safely without ambiguous truth-value checks."""
    if response is None:
        return False, "Response is None"
    if not isinstance(response, np.ndarray):
        return False, f"Expected numpy.ndarray, got {type(response).__name__}"
    if response.size == 0:
        return False, "Response array is empty"
    if response.shape[:2] != expected_shape:
        return False, f"Response shape {response.shape[:2]} does not match image shape {expected_shape}"
    if not np.all(np.isfinite(response)):
        return False, "Response contains NaN or infinite values"
    return True, "Valid"


class FrequencyPage(QWidget):
    """Scientific desktop workspace for Frequency Domain Analysis."""

    navigate_dashboard = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.controller = TaskController(self)
        self.current_filename = "flower.jpg"
        self._current_image: np.ndarray | None = None

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Scroll area for responsive scaling across all display resolutions
        scroll = QScrollArea()
        scroll.setObjectName("frequencyScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        root_layout.addWidget(scroll)

        content_widget = QWidget()
        content_widget.setObjectName("frequencyContent")
        scroll.setWidget(content_widget)

        page_layout = QVBoxLayout(content_widget)
        page_layout.setContentsMargins(16, 10, 16, 12)
        page_layout.setSpacing(8)

        # ---------------------------------------------------------
        # 1. PAGE HEADER & BREADCRUMBS
        # ---------------------------------------------------------
        header_container = QWidget()
        header_layout = QHBoxLayout(header_container)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(3)

        # Breadcrumbs: Home > Frequency Analysis
        crumb_layout = QHBoxLayout()
        crumb_layout.setContentsMargins(0, 0, 0, 0)
        crumb_layout.setSpacing(6)

        btn_home = QPushButton("Home")
        btn_home.setObjectName("crumbLink")
        btn_home.setCursor(Qt.PointingHandCursor)
        btn_home.clicked.connect(self.navigate_dashboard.emit)
        crumb_layout.addWidget(btn_home)

        sep = QLabel("›")
        sep.setObjectName("crumbSep")
        crumb_layout.addWidget(sep)

        crumb_current = QLabel("Frequency Analysis")
        crumb_current.setObjectName("crumbCurrent")
        crumb_layout.addWidget(crumb_current)
        crumb_layout.addStretch()

        text_col.addLayout(crumb_layout)

        title_lbl = QLabel("Frequency Analysis")
        title_lbl.setObjectName("pageTitle")
        text_col.addWidget(title_lbl)

        sub_lbl = QLabel("Analyze images in the frequency domain using DFT, filters and their spectrum.")
        sub_lbl.setObjectName("pageSubtitle")
        text_col.addWidget(sub_lbl)

        header_layout.addLayout(text_col, 1)

        # Right side: View Theory button
        self.btn_theory = QPushButton("  View Theory")
        self.btn_theory.setObjectName("theoryActionBtn")
        self.btn_theory.setIcon(QIcon(create_book_pixmap(14, "#2563eb")))
        self.btn_theory.setCursor(Qt.PointingHandCursor)
        self.btn_theory.clicked.connect(self._open_theory_dialog)
        header_layout.addWidget(self.btn_theory)

        page_layout.addWidget(header_container)

        # ---------------------------------------------------------
        # 2. ANALYSIS OPTIONS PANEL (Single Horizontal Row)
        # ---------------------------------------------------------
        options_card = QFrame()
        options_card.setObjectName("analysisOptionsCard")
        options_layout = QVBoxLayout(options_card)
        options_layout.setContentsMargins(14, 10, 14, 10)
        options_layout.setSpacing(8)

        # Options Card Header
        opt_hdr = QHBoxLayout()
        opt_hdr.setSpacing(8)
        gear_lbl = QLabel()
        gear_lbl.setPixmap(create_gear_pixmap(15, "#2563eb"))
        opt_hdr.addWidget(gear_lbl)

        opt_title = QLabel("Analysis Options")
        opt_title.setObjectName("sectionHeaderTitle")
        opt_hdr.addWidget(opt_title)
        opt_hdr.addStretch()

        # Mini status / progress indicator
        self.status_msg = QLabel("Ready to analyze frequency spectrum")
        self.status_msg.setStyleSheet("font-size: 11px; color: #64748b;")
        opt_hdr.addWidget(self.status_msg)

        options_layout.addLayout(opt_hdr)

        # Controls Row (Horizontal flow)
        controls_row = QHBoxLayout()
        controls_row.setSpacing(12)

        # 1. Input Image Pill
        img_pill_frame = QFrame()
        img_pill_frame.setObjectName("testImagePill")
        pill_layout = QHBoxLayout(img_pill_frame)
        pill_layout.setContentsMargins(6, 4, 8, 4)
        pill_layout.setSpacing(8)

        self.thumb_lbl = QLabel()
        self.thumb_lbl.setFixedSize(30, 30)
        self.thumb_lbl.setStyleSheet("border-radius: 4px; background: #e2e8f0;")
        self.thumb_lbl.setAlignment(Qt.AlignCenter)
        pill_layout.addWidget(self.thumb_lbl)

        meta_col = QVBoxLayout()
        meta_col.setContentsMargins(0, 0, 0, 0)
        meta_col.setSpacing(1)
        self.lbl_filename = QLabel("flower.jpg")
        self.lbl_filename.setStyleSheet("font-size: 11.5px; font-weight: 700; color: #0f172a;")
        self.lbl_dims = QLabel("512 × 512 | RGB")
        self.lbl_dims.setStyleSheet("font-size: 10px; color: #64748b;")
        meta_col.addWidget(self.lbl_filename)
        meta_col.addWidget(self.lbl_dims)
        pill_layout.addLayout(meta_col)

        self.btn_change_image = QPushButton("Change")
        self.btn_change_image.setObjectName("pillChangeBtn")
        self.btn_change_image.setCursor(Qt.PointingHandCursor)
        self.btn_change_image.clicked.connect(self._choose_image)
        pill_layout.addWidget(self.btn_change_image)

        controls_row.addWidget(img_pill_frame)

        # 2. Transform Type
        col_transform = QVBoxLayout()
        col_transform.setSpacing(2)
        lbl_trans = QLabel("Transform Type")
        lbl_trans.setObjectName("paramLabel")
        self.combo_transform = QComboBox()
        self.combo_transform.setObjectName("settingsCombo")
        self.combo_transform.addItems(["DFT (Fourier)", "DCT (Cosine)"])
        col_transform.addWidget(lbl_trans)
        col_transform.addWidget(self.combo_transform)
        controls_row.addLayout(col_transform)

        # 3. Display Spectrum
        col_spectrum = QVBoxLayout()
        col_spectrum.setSpacing(2)
        lbl_spec = QLabel("Display Spectrum")
        lbl_spec.setObjectName("paramLabel")
        self.combo_spectrum = QComboBox()
        self.combo_spectrum.setObjectName("settingsCombo")
        self.combo_spectrum.addItems(["Log Magnitude", "Magnitude", "Phase Spectrum", "Power Spectrum"])
        col_spectrum.addWidget(lbl_spec)
        col_spectrum.addWidget(self.combo_spectrum)
        controls_row.addLayout(col_spectrum)

        # 4. Apply Filter (Optional)
        col_filter = QVBoxLayout()
        col_filter.setSpacing(2)
        lbl_filt = QLabel("Apply Filter (Optional)")
        lbl_filt.setObjectName("paramLabel")
        self.combo_filter = QComboBox()
        self.combo_filter.setObjectName("settingsCombo")
        self.combo_filter.addItems([
            "Gaussian Low Pass",
            "Gaussian High Pass",
            "Butterworth Low Pass",
            "Butterworth High Pass",
            "Ideal Low Pass",
            "None (All-Pass)",
        ])
        col_filter.addWidget(lbl_filt)
        col_filter.addWidget(self.combo_filter)
        controls_row.addLayout(col_filter)

        # 5. Filter Parameter (D0)
        col_d0 = QVBoxLayout()
        col_d0.setSpacing(2)
        lbl_d0 = QLabel("Filter Parameter (D₀)")
        lbl_d0.setObjectName("paramLabel")
        self.spin_d0 = QSpinBox()
        self.spin_d0.setObjectName("settingsSpin")
        self.spin_d0.setRange(1, 500)
        self.spin_d0.setValue(30)
        self.spin_d0.setSingleStep(5)
        self.spin_d0.setSuffix(" px")
        col_d0.addWidget(lbl_d0)
        col_d0.addWidget(self.spin_d0)
        controls_row.addLayout(col_d0)

        # 6. Restoration Response
        col_resp = QVBoxLayout()
        col_resp.setSpacing(2)
        lbl_resp = QLabel("Restoration Response")
        lbl_resp.setObjectName("paramLabel")
        self.combo_restoration_resp = QComboBox()
        self.combo_restoration_resp.setObjectName("settingsCombo")
        self.combo_restoration_resp.addItems([
            "Auto (Selected/Latest)",
            "Wiener Filter Response",
            "Inverse Filter Response",
            "Synthesized from Filter",
        ])
        col_resp.addWidget(lbl_resp)
        col_resp.addWidget(self.combo_restoration_resp)
        controls_row.addLayout(col_resp)

        # 7. Run Analysis Button
        col_btn = QVBoxLayout()
        col_btn.setSpacing(2)
        col_btn.addWidget(QLabel(""))  # Spacing alignment
        self.btn_run = QPushButton("  Run Analysis")
        self.btn_run.setObjectName("runComparisonBtn")
        self.btn_run.setIcon(QIcon(create_play_pixmap(12, "#ffffff")))
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.clicked.connect(self.run_analysis)
        col_btn.addWidget(self.btn_run)
        controls_row.addLayout(col_btn)

        options_layout.addLayout(controls_row)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("analysisProgressBar")
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        options_layout.addWidget(self.progress_bar)

        page_layout.addWidget(options_card)

        # ---------------------------------------------------------
        # 3. 3×2 FREQUENCY VISUALIZATION GRID
        # ---------------------------------------------------------
        grid_container = QWidget()
        grid_layout = QGridLayout(grid_container)
        grid_layout.setContentsMargins(0, 0, 0, 0)
        grid_layout.setSpacing(10)

        # Row 1
        # Card 1: Original Sharp Reference
        self.card_original = ComparisonGalleryCard(
            title="Original Sharp Reference",
            dot_color="#2563eb",
            helper_text="Selected input image in natural color representation.",
        )
        self.card_original.setFixedHeight(175)
        grid_layout.addWidget(self.card_original, 0, 0)

        # Card 2: Reference DFT Spectrum (Log Magnitude)
        self.card_orig_spectrum = ComparisonGalleryCard(
            title="Reference DFT Spectrum (Log Magnitude)",
            dot_color="#f59e0b",
            helper_text="Centered 2D DFT magnitude spectrum log(1 + |F(u,v)|).",
        )
        self.card_orig_spectrum.setFixedHeight(175)
        grid_layout.addWidget(self.card_orig_spectrum, 0, 1)

        # Card 3: Gaussian H(u,v)
        self.card_h_transfer = ComparisonGalleryCard(
            title="Gaussian H(u,v)",
            dot_color="#6366f1",
            helper_text="Frequency response heatmap of the configured filter.",
        )
        self.card_h_transfer.setFixedHeight(175)
        grid_layout.addWidget(self.card_h_transfer, 0, 2)

        # Row 2
        # Card 4: Synthetic Degradation (Gaussian Blur)
        self.card_degraded = ComparisonGalleryCard(
            title="Synthetic Degradation (Gaussian Blur)",
            dot_color="#06b6d4",
            helper_text="Spatial output after applying frequency-domain filter.",
        )
        self.card_degraded.setFixedHeight(175)
        grid_layout.addWidget(self.card_degraded, 1, 0)

        # Card 5: Degraded DFT Spectrum (Log Magnitude)
        self.card_deg_spectrum = ComparisonGalleryCard(
            title="Degraded DFT Spectrum (Log Magnitude)",
            dot_color="#f43f5e",
            helper_text="Degraded 2D DFT spectrum showing high-frequency attenuation.",
        )
        self.card_deg_spectrum.setFixedHeight(175)
        grid_layout.addWidget(self.card_deg_spectrum, 1, 1)

        # Card 6: Restoration Filter Response
        self.card_restoration_resp = ComparisonGalleryCard(
            title="Restoration Filter Response",
            dot_color="#10b981",
            helper_text="Frequency response of Wiener / Inverse restoration filter.",
        )
        self.card_restoration_resp.setFixedHeight(175)
        grid_layout.addWidget(self.card_restoration_resp, 1, 2)

        for col in range(3):
            grid_layout.setColumnStretch(col, 1)
        for row in range(2):
            grid_layout.setRowStretch(row, 1)

        page_layout.addWidget(grid_container)

        # ---------------------------------------------------------
        # 4. BOTTOM PANELS: Mathematical Model & Observations
        # ---------------------------------------------------------
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(10)

        # Left Card: Mathematical Model
        math_card = QFrame()
        math_card.setObjectName("mathModelCard")
        math_layout = QVBoxLayout(math_card)
        math_layout.setContentsMargins(14, 12, 14, 12)
        math_layout.setSpacing(8)

        math_hdr = QHBoxLayout()
        math_hdr.setSpacing(8)
        math_icon = QLabel()
        math_icon.setPixmap(create_math_pixmap(15, "#2563eb"))
        math_hdr.addWidget(math_icon)
        math_title = QLabel("Mathematical Model")
        math_title.setObjectName("sectionHeaderTitle")
        math_hdr.addWidget(math_title)
        math_hdr.addStretch()
        math_layout.addLayout(math_hdr)

        eq_box = QFrame()
        eq_box.setObjectName("mathEquationBox")
        eq_box_layout = QVBoxLayout(eq_box)
        eq_box_layout.setContentsMargins(10, 8, 10, 8)
        eq_box_layout.setSpacing(4)

        eq_spatial = QLabel("<b>Spatial-domain degradation model:</b><br><span style='font-family: Consolas, monospace; color: #1e3a8a; font-size: 11px;'>g(x,y) = h(x,y) * f(x,y) + n(x,y)</span>")
        eq_spatial.setStyleSheet("font-size: 11px; color: #334155;")
        eq_box_layout.addWidget(eq_spatial)

        eq_freq = QLabel("<b>Frequency-domain model:</b><br><span style='font-family: Consolas, monospace; color: #1e3a8a; font-size: 11px;'>G(u,v) = H(u,v)F(u,v) + N(u,v)</span>")
        eq_freq.setStyleSheet("font-size: 11px; color: #334155;")
        eq_box_layout.addWidget(eq_freq)
        math_layout.addWidget(eq_box)

        legend_box = QLabel(
            "<b>Notation Breakdown:</b><br>"
            "• <b>f(x,y)</b>: original image &nbsp;&nbsp;|&nbsp;&nbsp; <b>F(u,v)</b>: original image spectrum<br>"
            "• <b>h(x,y)</b>: point spread function (PSF) &nbsp;&nbsp;|&nbsp;&nbsp; <b>H(u,v)</b>: degradation transfer function<br>"
            "• <b>g(x,y)</b>: degraded image &nbsp;&nbsp;|&nbsp;&nbsp; <b>G(u,v)</b>: degraded image spectrum<br>"
            "• <b>n(x,y)</b>: noise &nbsp;&nbsp;|&nbsp;&nbsp; <b>N(u,v)</b>: noise spectrum"
        )
        legend_box.setStyleSheet("font-size: 10.5px; color: #475569; line-height: 1.4;")
        legend_box.setWordWrap(True)
        math_layout.addWidget(legend_box)
        math_layout.addStretch()

        bottom_row.addWidget(math_card, 1)

        # Right Card: Observations
        obs_card = QFrame()
        obs_card.setObjectName("observationsCard")
        obs_layout = QVBoxLayout(obs_card)
        obs_layout.setContentsMargins(14, 12, 14, 12)
        obs_layout.setSpacing(8)

        obs_hdr = QHBoxLayout()
        obs_hdr.setSpacing(8)
        obs_icon = QLabel()
        obs_icon.setPixmap(create_lightbulb_pixmap(16, "#2563eb"))
        obs_hdr.addWidget(obs_icon)
        obs_title = QLabel("Observations")
        obs_title.setObjectName("sectionHeaderTitle")
        obs_hdr.addWidget(obs_title)
        obs_hdr.addStretch()
        obs_layout.addLayout(obs_hdr)

        self.obs_bullets = QLabel(
            "<ul style='margin-left: -20px; color: #334155; font-size: 11px; line-height: 1.5;'>"
            "<li><b>Gaussian blur attenuates high-frequency components</b> representing fine edges and intricate textures.</li>"
            "<li><b>The degraded image spectrum shows reduced high-frequency content</b>, with spectral energy heavily concentrated near the DC center.</li>"
            "<li><b>Restoration filters attempt to recover lost frequency information</b> by inverting the transfer function H(u,v).</li>"
            "<li><b>The filter response determines which frequencies are amplified or attenuated</b> while controlling noise amplification.</li>"
            "</ul>"
        )
        self.obs_bullets.setStyleSheet("font-size: 11px; color: #334155;")
        self.obs_bullets.setWordWrap(True)
        obs_layout.addWidget(self.obs_bullets)

        # Dynamic spectral stats strip
        self.stats_strip = QLabel("Spectral Metrics: Run analysis to calculate high-frequency roll-off.")
        self.stats_strip.setStyleSheet("""
            background: #eff6ff;
            color: #1e40af;
            font-size: 10.5px;
            font-weight: 600;
            padding: 6px 10px;
            border: 1px solid #bfdbfe;
            border-radius: 6px;
        """)
        obs_layout.addWidget(self.stats_strip)
        obs_layout.addStretch()

        bottom_row.addWidget(obs_card, 1)

        page_layout.addLayout(bottom_row)

        # Connect TaskController signals
        self.controller.progress.connect(self._on_progress)
        self.controller.result.connect(self._on_result)
        self.controller.error.connect(self._on_error)
        self.controller.busy_changed.connect(self._on_busy)
        self.state.changed.connect(self._on_state_changed)

        # Initialize image
        self._ensure_initial_image()

    # -------------------------------------------------------------
    # IMAGE MANAGEMENT & INITIALIZATION
    # -------------------------------------------------------------
    def _on_state_changed(self):
        """Synchronize with project state changes from other workspaces."""
        d = self.state.data
        if d.original is not None and (self._current_image is None or self._current_image is not d.original):
            fname = Path(d.path).name if d.path else "observation.png"
            self._set_active_image(d.original, fname)

    def _ensure_initial_image(self):
        """Ensure an active image is ready in state or load default benchmark asset."""
        d = self.state.data
        if d.original is not None:
            self._set_active_image(d.original, "loaded_image.png")
            return

        # Attempt to load assets/flower-reference.png
        ref_path = Path(__file__).resolve().parent.parent / "assets" / "flower-reference.png"
        if ref_path.exists():
            try:
                img = read_image(str(ref_path))
                self.state.data.original = img
                self._set_active_image(img, "flower.jpg")
                return
            except Exception as e:
                logger.warning("Could not load default reference flower: %s", e)

        # Procedural fallback pattern
        grid = np.zeros((256, 256, 3), dtype=np.uint8)
        grid[::32, :] = [200, 200, 200]
        grid[:, ::32] = [200, 200, 200]
        grid[64:192, 64:192] = [70, 130, 240]
        self.state.data.original = grid
        self._set_active_image(grid, "synthetic_grid.png")

    def _set_active_image(self, image: np.ndarray, filename: str):
        """Update active input image, thumbnail pill, and original card."""
        self._current_image = image
        self.current_filename = filename
        h, w = image.shape[:2]
        ch = "RGB" if image.ndim == 3 and image.shape[2] >= 3 else "Grayscale"

        self.lbl_filename.setText(filename)
        self.lbl_dims.setText(f"{w} × {h} | {ch}")

        # Render thumbnail
        qimg = to_qimage(image)
        pix = QPixmap.fromImage(qimg).scaled(30, 30, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        self.thumb_lbl.setPixmap(pix)

        # Set image in original card
        self.card_original.set_image(image)

    def _choose_image(self):
        """Open file dialog to pick a new test image."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Input Image for Frequency Analysis",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff);;All Files (*.*)",
        )
        if not path:
            return
        try:
            img = read_image(path)
            fname = Path(path).name
            d = self.state.data
            d.original = img
            d.path = path
            # Invalidate dependent responses and degraded observations from previous image
            d.degraded = None
            d.otf = None
            d.inverse = None
            d.wiener = None
            d.inverse_response = None
            d.wiener_response = None
            d.inverse_metrics = None
            d.wiener_metrics = None
            d.last_restoration_method = None

            self._set_active_image(img, fname)
            self.status_msg.setText(f"Loaded {fname} — click Run Analysis")
            self.state.notify(f"Loaded {fname} for frequency analysis")
        except Exception as exc:
            logger.exception("Failed to load chosen image")
            QMessageBox.critical(self, "Load Image Failed", f"Could not load image: {exc}")

    def _open_theory_dialog(self):
        """Open the interactive frequency theory dialog modal."""
        dlg = FrequencyTheoryDialog(self)
        dlg.exec()

    # -------------------------------------------------------------
    # ASYNCHRONOUS FREQUENCY ANALYSIS
    # -------------------------------------------------------------
    def run_analysis(self):
        """Execute frequency analysis worker task with configured parameters."""
        d = self.state.data
        img = self._current_image if self._current_image is not None else d.original
        if img is None:
            QMessageBox.warning(self, "No Image Selected", "Please select or load an input image first.")
            return

        if not isinstance(img, np.ndarray) or img.size == 0 or img.ndim not in (2, 3):
            QMessageBox.warning(self, "Invalid Image", "The loaded image data is invalid.")
            return

        if not np.all(np.isfinite(img)):
            QMessageBox.warning(self, "Invalid Numerical Values", "The input image contains NaN or infinite values.")
            return

        transform_type = self.combo_transform.currentText()
        spectrum_mode = self.combo_spectrum.currentText()
        filter_type = self.combo_filter.currentText()
        d0_val = float(self.spin_d0.value())

        # Update card title for filter transfer function to reflect selected filter
        self.card_h_transfer.card_title = f"{filter_type.split()[0]} H(u,v)"
        self.card_h_transfer.title_label.setText(f"{filter_type.split()[0]} H(u,v)")

        # Determine response selection based on combo and state
        shape = img.shape[:2]
        resp_selection_mode = getattr(self, "combo_restoration_resp", None)
        mode_text = resp_selection_mode.currentText() if resp_selection_mode else "Auto (Selected/Latest)"

        wiener_valid, w_reason = validate_frequency_response(d.wiener_response, shape)
        inverse_valid, inv_reason = validate_frequency_response(d.inverse_response, shape)

        # Clear stale responses if shapes are mismatched with active image
        if d.wiener_response is not None and not wiener_valid and "shape" in w_reason:
            logger.warning("Discarding stale Wiener response with mismatched shape: %s", w_reason)
            d.wiener_response = None
        if d.inverse_response is not None and not inverse_valid and "shape" in inv_reason:
            logger.warning("Discarding stale Inverse response with mismatched shape: %s", inv_reason)
            d.inverse_response = None

        selected_response = None
        response_source = "synthesized"

        if "Wiener" in mode_text:
            if wiener_valid:
                selected_response = d.wiener_response
                response_source = "wiener"
            else:
                logger.warning("Wiener response requested but unavailable (%s); synthesizing response.", w_reason)
                self.status_msg.setText("Wiener response not yet computed; synthesizing response from H(u,v)...")
                response_source = "synthesized"
        elif "Inverse" in mode_text:
            if inverse_valid:
                selected_response = d.inverse_response
                response_source = "inverse"
            else:
                logger.warning("Inverse response requested but unavailable (%s); synthesizing response.", inv_reason)
                self.status_msg.setText("Inverse response not yet computed; synthesizing response from H(u,v)...")
                response_source = "synthesized"
        elif "Synthesized" in mode_text:
            selected_response = None
            response_source = "synthesized"
        else:
            # Auto (Selected/Latest)
            intended_method = getattr(d, "last_restoration_method", None)
            if intended_method == "inverse":
                if inverse_valid:
                    selected_response = d.inverse_response
                    response_source = "inverse"
                elif wiener_valid:
                    selected_response = d.wiener_response
                    response_source = "wiener"
            elif intended_method == "wiener":
                if wiener_valid:
                    selected_response = d.wiener_response
                    response_source = "wiener"
                elif inverse_valid:
                    selected_response = d.inverse_response
                    response_source = "inverse"
            else:
                # If neither was recorded as last, check whichever is available
                if wiener_valid and inverse_valid:
                    # Prefer the one matching an active restored image
                    if d.inverse is not None and d.wiener is None:
                        selected_response = d.inverse_response
                        response_source = "inverse"
                    else:
                        selected_response = d.wiener_response
                        response_source = "wiener"
                elif wiener_valid:
                    selected_response = d.wiener_response
                    response_source = "wiener"
                elif inverse_valid:
                    selected_response = d.inverse_response
                    response_source = "inverse"
                else:
                    selected_response = None
                    response_source = "synthesized"

        self.status_msg.setText("Calculating 2D spectra and transfer functions...")
        self.controller.start(
            frequency_task(
                original=img,
                degraded=None,
                otf=d.otf if (d.otf is not None and getattr(d.otf, "shape", None) == shape) else None,
                kernel=d.kernel_size if d.kernel_size else 15,
                sigma=d.sigma if d.sigma else 3.0,
                response=selected_response,
                response_source=response_source,
                transform_type=transform_type,
                spectrum_mode=spectrum_mode,
                filter_type=filter_type,
                d0=d0_val,
                cmap="magma",
            )
        )

    def _on_progress(self, val: int, msg: str):
        self.progress_bar.setValue(val)
        self.status_msg.setText(msg)

    def _on_busy(self, busy: bool):
        self.btn_run.setEnabled(not busy)
        self.btn_change_image.setEnabled(not busy)
        self.combo_transform.setEnabled(not busy)
        self.combo_spectrum.setEnabled(not busy)
        self.combo_filter.setEnabled(not busy)
        self.spin_d0.setEnabled(not busy)
        if hasattr(self, "combo_restoration_resp"):
            self.combo_restoration_resp.setEnabled(not busy)
        self.progress_bar.setVisible(busy)

    def _on_error(self, err_msg: str):
        self.status_msg.setText("Analysis failed")
        QMessageBox.critical(self, "Frequency Analysis Failed", err_msg)

    def _on_result(self, result: dict):
        """Render all six computed visualization cards and update observations."""
        try:
            # 1. Original Image
            self.card_original.set_image(result["original"])

            # 2. Reference Spectrum (Colormapped RGB)
            self.card_orig_spectrum.set_image(result["original_spectrum_rgb"])

            # 3. Transfer Function H(u,v) (Colormapped RGB)
            self.card_h_transfer.set_image(result["h_transfer_rgb"])

            # 4. Degraded Image
            self.card_degraded.set_image(result["degraded"])

            # 5. Degraded Spectrum (Colormapped RGB)
            self.card_deg_spectrum.set_image(result["degraded_spectrum_rgb"])

            # 6. Restoration Response (Colormapped RGB)
            self.card_restoration_resp.set_image(result["response_rgb"])
            source = result.get("response_source", "synthesized")
            if source == "wiener":
                title_text = "Wiener Filter Response W(u,v)"
            elif source == "inverse":
                title_text = "Inverse Filter Response W(u,v)"
            else:
                title_text = "Restoration Filter Response W(u,v)"
            self.card_restoration_resp.card_title = title_text
            self.card_restoration_resp.title_label.setText(title_text)

            # Update State Data
            self.state.data.degraded = result["degraded"]
            self.state.data.otf = result["otf"]

            # Update Observations Panel with Dynamic Statistics
            metrics = result.get("metrics", {})
            hf_atten = metrics.get("hf_attenuation_pct", 0.0)
            d0_used = int(metrics.get("cutoff_d0", 30))
            filt_name = result.get("filter_type", "Gaussian Low Pass")

            self.stats_strip.setText(
                f"<b>Spectral Metrics:</b> Cutoff D₀ = {d0_used} px &nbsp;&nbsp;•&nbsp;&nbsp; "
                f"High-Frequency Energy Attenuation = {hf_atten:.1f}% &nbsp;&nbsp;•&nbsp;&nbsp; "
                f"Transform: {result['transform_type']}"
            )

            self.obs_bullets.setText(
                f"<ul style='margin-left: -20px; color: #334155; font-size: 11px; line-height: 1.5;'>"
                f"<li><b>{filt_name} attenuates frequencies beyond radial distance D₀ = {d0_used} px</b>, suppressing edges and fine textures.</li>"
                f"<li><b>The degraded spectrum exhibits a {hf_atten:.1f}% reduction in high-frequency energy</b> relative to the reference spectrum.</li>"
                f"<li><b>Spatial output reflects low-pass smoothing</b>, eliminating sharp boundaries corresponding to the attenuated spectral perimeter.</li>"
                f"<li><b>The restoration filter response W(u,v) shows peak amplification at intermediate frequencies</b> while suppressing high-frequency noise poles.</li>"
                f"</ul>"
            )

            self.status_msg.setText("Analysis complete")
            self.state.notify("Frequency analysis updated successfully")
            logger.info("Frequency analysis rendered successfully: %s, D0=%s", filt_name, d0_used)

        except Exception as exc:
            logger.exception("Failed to render frequency analysis results")
            QMessageBox.warning(self, "Rendering Error", f"Could not render results: {exc}")
