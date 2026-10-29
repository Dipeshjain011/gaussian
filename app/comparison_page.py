"""DIP Studio — Restoration Comparison Laboratory Page.

A compact, scientific desktop interface for side-by-side visual evaluation,
quantitative performance metrics, and graphical comparison of image restoration techniques.
"""
from __future__ import annotations

import os
from pathlib import Path
import time
import numpy as np
import pandas as pd

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from evaluation.analysis import comparison_text
from evaluation.metrics import format_psnr, image_metrics
from image_processing.gaussian_degradation import gaussian_otf
from image_processing.inverse_filter import inverse_restore
from image_processing.preprocessing import add_gaussian_noise, gaussian_blur, read_image
from image_processing.wiener_filter import wiener_restore
from utils.image_utils import to_qimage
from utils.thread_utils import TaskController
from workers.comparison_worker import comparison_task
from visualization.plots import PlotCanvas
from .comparison_gallery_card import ComparisonGalleryCard
from .ui_icons import (
    create_export_pixmap,
    create_gear_pixmap,
    create_play_pixmap,
)


class ComparisonPage(QWidget):
    """Scientific desktop workspace for comprehensive Restoration Comparison."""

    navigate_dashboard = Signal()
    navigate_restoration = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.controller = TaskController(self)
        self.controller.progress.connect(self._on_progress)
        self.controller.result.connect(self._on_result)
        self.controller.error.connect(self._on_error)
        self.controller.cancelled.connect(self._on_cancelled)
        self.controller.busy_changed.connect(self._on_busy)
        self.degraded_metrics: dict | None = None

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Scroll area for responsive scaling
        scroll = QScrollArea()
        scroll.setObjectName("comparisonScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        root_layout.addWidget(scroll)

        content_widget = QWidget()
        content_widget.setObjectName("comparisonContent")
        scroll.setWidget(content_widget)

        page_layout = QVBoxLayout(content_widget)
        page_layout.setContentsMargins(20, 14, 20, 18)
        page_layout.setSpacing(10)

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

        # Breadcrumbs: Home > Restoration Lab > Restoration Comparison
        crumb_layout = QHBoxLayout()
        crumb_layout.setContentsMargins(0, 0, 0, 0)
        crumb_layout.setSpacing(6)

        self.home_link = QPushButton("Home")
        self.home_link.setObjectName("breadcrumbLink")
        self.home_link.setCursor(Qt.PointingHandCursor)
        self.home_link.clicked.connect(self.navigate_dashboard.emit)
        crumb_layout.addWidget(self.home_link)

        sep1 = QLabel("›")
        sep1.setObjectName("breadcrumbSep")
        crumb_layout.addWidget(sep1)

        self.restoration_link = QPushButton("Restoration Lab")
        self.restoration_link.setObjectName("breadcrumbLink")
        self.restoration_link.setCursor(Qt.PointingHandCursor)
        self.restoration_link.clicked.connect(self.navigate_restoration.emit)
        crumb_layout.addWidget(self.restoration_link)

        sep2 = QLabel("›")
        sep2.setObjectName("breadcrumbSep")
        crumb_layout.addWidget(sep2)

        crumb_active = QLabel("Restoration Comparison")
        crumb_active.setObjectName("breadcrumbActive")
        crumb_layout.addWidget(crumb_active)
        crumb_layout.addStretch()

        text_col.addLayout(crumb_layout)

        page_title = QLabel("Restoration Comparison")
        page_title.setObjectName("pageTitle")
        text_col.addWidget(page_title)

        page_sub = QLabel(
            "Compare different image restoration techniques and analyze their performance using quantitative metrics."
        )
        page_sub.setObjectName("pageSubtitle")
        text_col.addWidget(page_sub)

        header_layout.addLayout(text_col, 1)

        # Right: Export Comparison button
        self.export_btn = QPushButton("  Export Comparison")
        self.export_btn.setObjectName("exportComparisonBtn")
        self.export_btn.setCursor(Qt.PointingHandCursor)
        self.export_btn.setIcon(QIcon(create_export_pixmap(14, "#2563eb")))
        self.export_btn.setFixedHeight(34)
        self.export_btn.clicked.connect(self.export_comparison)
        header_layout.addWidget(self.export_btn)

        page_layout.addWidget(header_container)

        # ---------------------------------------------------------
        # 2. COMPARISON SETTINGS CARD (Single Horizontal Row)
        # ---------------------------------------------------------
        self.settings_card = QFrame()
        self.settings_card.setObjectName("comparisonSettingsCard")
        settings_outer_layout = QVBoxLayout(self.settings_card)
        settings_outer_layout.setContentsMargins(14, 8, 14, 10)
        settings_outer_layout.setSpacing(6)

        # Card Title Bar
        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        cog = QLabel()
        cog.setFixedSize(14, 14)
        cog.setPixmap(create_gear_pixmap(14, "#2563eb"))
        title_row.addWidget(cog)
        card_heading = QLabel("Comparison Settings")
        card_heading.setObjectName("settingsCardTitle")
        title_row.addWidget(card_heading)
        title_row.addStretch()
        settings_outer_layout.addLayout(title_row)

        # Single row controls
        controls_row = QHBoxLayout()
        controls_row.setSpacing(12)

        # A. Test Image Pill
        self.image_pill = QFrame()
        self.image_pill.setObjectName("testImagePill")
        pill_layout = QHBoxLayout(self.image_pill)
        pill_layout.setContentsMargins(6, 3, 8, 3)
        pill_layout.setSpacing(6)

        self.pill_thumb = QLabel()
        self.pill_thumb.setFixedSize(28, 28)
        self.pill_thumb.setObjectName("pillThumb")
        self.pill_thumb.setAlignment(Qt.AlignCenter)
        self.pill_thumb.setStyleSheet("background: #e2e8f0; border-radius: 4px;")
        pill_layout.addWidget(self.pill_thumb)

        pill_text_layout = QVBoxLayout()
        pill_text_layout.setContentsMargins(0, 0, 0, 0)
        pill_text_layout.setSpacing(0)

        self.pill_name = QLabel("No image selected")
        self.pill_name.setObjectName("pillName")
        pill_text_layout.addWidget(self.pill_name)

        self.pill_meta = QLabel("Click to load")
        self.pill_meta.setObjectName("pillMeta")
        pill_text_layout.addWidget(self.pill_meta)

        pill_layout.addLayout(pill_text_layout)

        self.pill_change_btn = QPushButton("Change")
        self.pill_change_btn.setObjectName("pillChangeBtn")
        self.pill_change_btn.setCursor(Qt.PointingHandCursor)
        self.pill_change_btn.clicked.connect(self.choose_image)
        pill_layout.addWidget(self.pill_change_btn)

        controls_row.addWidget(self.image_pill)

        # B. Degradation dropdown
        deg_layout = QVBoxLayout()
        deg_layout.setSpacing(2)
        deg_lbl = QLabel("Degradation")
        deg_lbl.setObjectName("compactFieldLabel")
        self.degradation_combo = QComboBox()
        self.degradation_combo.setObjectName("compactInput")
        self.degradation_combo.addItems(["Gaussian Blur"])
        self.degradation_combo.setFixedHeight(28)
        deg_layout.addWidget(deg_lbl)
        deg_layout.addWidget(self.degradation_combo)
        controls_row.addLayout(deg_layout)

        # C. Kernel Size
        kernel_layout = QVBoxLayout()
        kernel_layout.setSpacing(2)
        k_lbl = QLabel("Kernel Size")
        k_lbl.setObjectName("compactFieldLabel")
        self.kernel_input = QSpinBox()
        self.kernel_input.setObjectName("compactInput")
        self.kernel_input.setRange(3, 31)
        self.kernel_input.setSingleStep(2)
        self.kernel_input.setValue(15)
        self.kernel_input.setFixedHeight(28)
        kernel_layout.addWidget(k_lbl)
        kernel_layout.addWidget(self.kernel_input)
        controls_row.addLayout(kernel_layout)

        # D. Sigma
        sigma_layout = QVBoxLayout()
        sigma_layout.setSpacing(2)
        s_lbl = QLabel("Sigma (σ)")
        s_lbl.setObjectName("compactFieldLabel")
        self.sigma_input = QDoubleSpinBox()
        self.sigma_input.setObjectName("compactInput")
        self.sigma_input.setRange(0.1, 10.0)
        self.sigma_input.setSingleStep(0.1)
        self.sigma_input.setDecimals(2)
        self.sigma_input.setValue(3.0)
        self.sigma_input.setFixedHeight(28)
        sigma_layout.addWidget(s_lbl)
        sigma_layout.addWidget(self.sigma_input)
        controls_row.addLayout(sigma_layout)

        # E. Noise Level
        noise_layout = QVBoxLayout()
        noise_layout.setSpacing(2)
        n_lbl = QLabel("Noise Level")
        n_lbl.setObjectName("compactFieldLabel")
        self.noise_input = QDoubleSpinBox()
        self.noise_input.setObjectName("compactInput")
        self.noise_input.setRange(0.0, 1.0)
        self.noise_input.setSingleStep(0.01)
        self.noise_input.setDecimals(3)
        self.noise_input.setValue(0.0)
        self.noise_input.setFixedHeight(28)
        noise_layout.addWidget(n_lbl)
        noise_layout.addWidget(self.noise_input)
        controls_row.addLayout(noise_layout)

        # F. Run & Cancel Comparison Action Buttons
        run_box = QVBoxLayout()
        run_box.setSpacing(2)
        run_placeholder = QLabel(" ")
        run_placeholder.setObjectName("compactFieldLabel")
        run_box.addWidget(run_placeholder)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        self.run_btn = QPushButton("  Run Comparison")
        self.run_btn.setObjectName("runComparisonBtn")
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.setIcon(QIcon(create_play_pixmap(11, "#ffffff")))
        self.run_btn.setFixedHeight(28)
        self.run_btn.clicked.connect(self.run_comparison)
        btn_row.addWidget(self.run_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("cancelComparisonBtn")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.setFixedHeight(28)
        self.cancel_btn.setStyleSheet("""
            QPushButton#cancelComparisonBtn {
                background: #fee2e2;
                color: #b91c1c;
                border: 1px solid #fca5a5;
                border-radius: 6px;
                padding: 4px 10px;
                font-weight: 600;
            }
            QPushButton#cancelComparisonBtn:hover {
                background: #fecaca;
            }
        """)
        self.cancel_btn.clicked.connect(self.cancel_comparison)
        self.cancel_btn.setVisible(False)
        btn_row.addWidget(self.cancel_btn)

        run_box.addLayout(btn_row)
        controls_row.addLayout(run_box)

        controls_row.addStretch()
        settings_outer_layout.addLayout(controls_row)

        # Progress bar & Status text strip
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("comparisonProgressBar")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setStyleSheet("""
            QProgressBar#comparisonProgressBar {
                border: none;
                background: #e2e8f0;
                border-radius: 2px;
            }
            QProgressBar#comparisonProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #4f46e5);
                border-radius: 2px;
            }
        """)
        self.progress_bar.setVisible(False)
        settings_outer_layout.addWidget(self.progress_bar)

        self.status_lbl = QLabel("")
        self.status_lbl.setObjectName("comparisonStatusLabel")
        self.status_lbl.setStyleSheet("color: #64748b; font-size: 11px; padding-top: 2px;")
        self.status_lbl.setVisible(False)
        settings_outer_layout.addWidget(self.status_lbl)

        page_layout.addWidget(self.settings_card)

        # ---------------------------------------------------------
        # 3. FIVE-CARD IMAGE COMPARISON GALLERY (Horizontal Row)
        # ---------------------------------------------------------
        gallery_layout = QHBoxLayout()
        gallery_layout.setContentsMargins(0, 0, 0, 0)
        gallery_layout.setSpacing(10)

        self.card_original = ComparisonGalleryCard(
            "Original Image", dot_color="#2563eb", helper_text="Original sharp reference image"
        )
        self.card_degraded = ComparisonGalleryCard(
            "Blurred / Degraded", dot_color="#f59e0b", helper_text="Gaussian blurred observation"
        )
        self.card_inverse = ComparisonGalleryCard(
            "Inverse Filter", dot_color="#6366f1", helper_text="Restored via inverse filtering"
        )
        self.card_wiener = ComparisonGalleryCard(
            "Wiener Filter", dot_color="#10b981", helper_text="Restored via Wiener filtering"
        )
        self.card_reference = ComparisonGalleryCard(
            "True Reference", dot_color="#06b6d4", helper_text="Ground-truth reference image"
        )

        gallery_layout.addWidget(self.card_original, 1)
        gallery_layout.addWidget(self.card_degraded, 1)
        gallery_layout.addWidget(self.card_inverse, 1)
        gallery_layout.addWidget(self.card_wiener, 1)
        gallery_layout.addWidget(self.card_reference, 1)

        page_layout.addLayout(gallery_layout)

        # ---------------------------------------------------------
        # 4. LOWER SPLIT: QUANTITATIVE TABLE & PERFORMANCE CHART
        # ---------------------------------------------------------
        lower_layout = QHBoxLayout()
        lower_layout.setContentsMargins(0, 0, 0, 0)
        lower_layout.setSpacing(12)

        # Left Column: Quantitative Comparison Table Card
        self.table_card = QFrame()
        self.table_card.setObjectName("comparisonCard")
        table_card_layout = QVBoxLayout(self.table_card)
        table_card_layout.setContentsMargins(14, 10, 14, 12)
        table_card_layout.setSpacing(8)

        table_header = QHBoxLayout()
        table_title = QLabel("Quantitative Comparison")
        table_title.setObjectName("sectionCardTitle")
        table_header.addWidget(table_title)
        table_header.addStretch()
        table_card_layout.addLayout(table_header)

        # Table with 4 rows × 6 columns
        self.table = QTableWidget(4, 6)
        self.table.setObjectName("metricsTable")
        self.table.setHorizontalHeaderLabels([
            "Method", "MSE ↓", "PSNR (dB) ↑", "SSIM ↑", "MAE ↓", "Time (s) ↓"
        ])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setShowGrid(True)
        self.table.setWordWrap(False)
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.horizontalHeader().setFixedHeight(32)
        for col in range(6):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.Stretch if col > 0 else QHeaderView.ResizeToContents
            )
        self.table.setMinimumHeight(170)
        table_card_layout.addWidget(self.table, 1)

        lower_layout.addWidget(self.table_card, 55)

        # Right Column: Performance Analysis Chart Card
        self.chart_card = QFrame()
        self.chart_card.setObjectName("comparisonCard")
        chart_card_layout = QVBoxLayout(self.chart_card)
        chart_card_layout.setContentsMargins(14, 10, 14, 10)
        chart_card_layout.setSpacing(6)

        chart_header = QHBoxLayout()
        chart_title = QLabel("Performance Analysis")
        chart_title.setObjectName("sectionCardTitle")
        chart_header.addWidget(chart_title)
        chart_header.addStretch()
        chart_card_layout.addLayout(chart_header)

        self.canvas = PlotCanvas(1, 3, height=2.6)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.canvas.setMinimumHeight(170)
        chart_card_layout.addWidget(self.canvas, 1)

        lower_layout.addWidget(self.chart_card, 45)

        page_layout.addLayout(lower_layout, 1)

        # Listen to project state changes
        self.state.changed.connect(self.refresh)
        self.refresh()

    def choose_image(self):
        """Prompt user to choose an image file."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose image", "", "Images (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)"
        )
        if path:
            img = read_image(path)
            d = self.state.data
            d.path = path
            d.original = img
            d.controlled = True
            d.degraded = None
            d.inverse = None
            d.wiener = None
            d.otf = None
            d.inverse_metrics = None
            d.wiener_metrics = None
            self.degraded_metrics = None
            self.state.notify(f"Loaded {Path(path).name}")

    def run_comparison(self, sync: bool | None = None):
        """Execute the comparison pipeline asynchronously via TaskController."""
        d = self.state.data
        if d.original is None:
            QMessageBox.information(
                self, "Image Required", "Please choose an image to perform the restoration comparison."
            )
            return

        if self.controller.busy:
            return

        k_size = int(self.kernel_input.value())
        sigma = float(self.sigma_input.value())
        noise = float(self.noise_input.value())

        # Determine if we should run synchronously (for unit tests / pytest)
        is_test = sync if sync is not None else ("PYTEST_CURRENT_TEST" in os.environ)

        task_fn = comparison_task(
            image=d.original,
            kernel_size=k_size,
            sigma=sigma,
            noise_level=noise,
            controlled=d.controlled,
            threshold=0.08,
            wiener_k=0.03,
        )

        if is_test:
            class DummyContext:
                def check_cancelled(self): pass
                def report(self, val, msg): pass

            try:
                result = task_fn(DummyContext())
                self._on_result(result)
            except Exception as e:
                self._on_error(str(e))
            return

        self.progress_bar.setValue(0)
        self.status_lbl.setText("Starting restoration comparison...")
        self.controller.start(task_fn)

    def cancel_comparison(self):
        """Request cooperative cancellation of the running comparison task."""
        if self.controller.busy:
            self.status_lbl.setText("Cancelling comparison task...")
            self.controller.cancel()

    def _on_progress(self, pct: int, msg: str):
        self.progress_bar.setValue(pct)
        self.status_lbl.setText(msg)

    def _on_busy(self, busy: bool):
        self.run_btn.setEnabled(not busy)
        self.cancel_btn.setVisible(busy)
        self.cancel_btn.setEnabled(busy)
        self.progress_bar.setVisible(busy)
        self.status_lbl.setVisible(busy or bool(self.status_lbl.text()))
        self.kernel_input.setEnabled(not busy)
        self.sigma_input.setEnabled(not busy)
        self.noise_input.setEnabled(not busy)
        self.degradation_combo.setEnabled(not busy)
        self.pill_change_btn.setEnabled(not busy)
        if not busy:
            self.progress_bar.setValue(0)

    def _on_cancelled(self):
        self.status_lbl.setText("Comparison cancelled by user.")
        self.state.notify("Restoration comparison cancelled")

    def _on_error(self, err_msg: str):
        self.status_lbl.setText("Comparison failed")
        QMessageBox.critical(self, "Comparison Error", f"An error occurred during comparison: {err_msg}")
        self.state.notify("Restoration comparison failed")

    def _on_result(self, result: dict):
        d = self.state.data
        d.degraded = result["degraded"]
        d.inverse = result["inverse"]
        d.wiener = result["wiener"]
        d.otf = result["otf"]
        d.inverse_response = result.get("inverse_response")
        d.wiener_response = result.get("wiener_response")
        d.kernel_size = result["kernel_size"]
        d.sigma = result["sigma"]
        d.noise = result["noise"]
        d.inverse_time = result["inverse_time"]
        d.wiener_time = result["wiener_time"]
        d.inverse_metrics = result["inverse_metrics"]
        d.wiener_metrics = result["wiener_metrics"]
        self.degraded_metrics = result["degraded_metrics"]

        self.status_lbl.setText(f"Comparison completed in {result['total_time']:.3f}s")
        self.state.notify("Restoration comparison completed")

    def export_comparison(self):
        """Export quantitative comparison metrics and experiment parameters to CSV."""
        d = self.state.data
        if d.original is None:
            QMessageBox.information(self, "Export", "No image comparison has been run yet.")
            return

        rows = []
        methods_data = [
            ("Original (Reference)", {"MSE": 0.0, "PSNR": float("inf"), "SSIM": 1.0, "MAE": 0.0}, None),
            ("Blurred / Degraded", self.degraded_metrics, None),
            ("Inverse Filter", d.inverse_metrics, d.inverse_time),
            ("Wiener Filter", d.wiener_metrics, d.wiener_time),
        ]

        for method_name, metrics, exec_time in methods_data:
            if metrics is not None:
                is_ref = (method_name == "Original (Reference)")
                rows.append({
                    "Method": method_name,
                    "MSE": f"{metrics.get('MSE', 0.0):.6f}",
                    "PSNR_dB": format_psnr(metrics.get("PSNR"), is_reference=is_ref),
                    "SSIM": f"{metrics.get('SSIM', 0.0):.4f}",
                    "MAE": f"{metrics.get('MAE', 0.0):.4f}",
                    "Processing_Time_s": "—" if exec_time is None else f"{exec_time:.4f}",
                    "Kernel_Size": d.kernel_size,
                    "Sigma": d.sigma,
                    "Noise_Level": d.noise,
                })
            else:
                rows.append({
                    "Method": method_name,
                    "MSE": "N/A",
                    "PSNR_dB": "N/A",
                    "SSIM": "N/A",
                    "MAE": "N/A",
                    "Processing_Time_s": "—" if exec_time is None else f"{exec_time:.4f}",
                    "Kernel_Size": d.kernel_size,
                    "Sigma": d.sigma,
                    "Noise_Level": d.noise,
                })

        df = pd.DataFrame(rows)
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Comparison Results", "restoration_comparison.csv", "CSV (*.csv)"
        )
        if path:
            try:
                df.to_csv(path, index=False)
                self.state.notify(f"Exported comparison results to {Path(path).name}")
            except Exception as e:
                QMessageBox.warning(self, "Export Failed", f"Could not save file: {e}")

    def refresh(self):
        """Synchronize the interface with current ProjectState."""
        d = self.state.data

        # 1. Update Test Image Pill
        if d.original is not None:
            h, w = d.original.shape[:2]
            ch = "Grayscale" if d.original.ndim == 2 else "RGB"
            name = Path(d.path).name if d.path else "Sample Image"
            self.pill_name.setText(name)
            self.pill_meta.setText(f"{w} × {h} | {ch}")

            # Small 28x28 thumbnail preview
            qimg = to_qimage(d.original)
            thumb_pixmap = QPixmap.fromImage(qimg).scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.pill_thumb.setPixmap(thumb_pixmap)
        else:
            self.pill_name.setText("No image selected")
            self.pill_meta.setText("Click Change to load")
            self.pill_thumb.clear()
            self.pill_thumb.setText("🖼")

        # 2. Update Gallery Cards
        if d.controlled:
            self.card_original.set_title("Original Image")
            self.card_original.set_image(d.original)
            self.card_reference.set_title("True Reference")
            self.card_reference.set_image(d.original)
        else:
            self.card_original.set_title("Sharp Reference Unavailable")
            self.card_original.set_image(None)
            self.card_reference.set_title("No True Reference")
            self.card_reference.set_image(None)

        self.card_degraded.set_image(d.degraded)
        self.card_inverse.set_image(d.inverse)
        self.card_wiener.set_image(d.wiener)

        # 3. Update Quantitative Table
        self._populate_table()

        # 4. Update Performance Analysis Chart
        self._plot_metrics()

    def _populate_table(self):
        """Populate the 4×6 table with metrics and highlight the best valid values."""
        d = self.state.data

        # If degraded was computed without metrics being stored, compute them now if possible
        if d.controlled and d.original is not None and d.degraded is not None and self.degraded_metrics is None:
            try:
                self.degraded_metrics = image_metrics(d.original, d.degraded)
            except Exception:
                self.degraded_metrics = None

        row_defs = [
            ("Original (Reference)", {"MSE": 0.0, "PSNR": float("inf"), "SSIM": 1.0, "MAE": 0.0}, None),
            ("Blurred / Degraded", self.degraded_metrics, None),
            ("Inverse Filter", d.inverse_metrics, d.inverse_time),
            ("Wiener Filter", d.wiener_metrics, d.wiener_time),
        ]

        # Determine best values among the 3 tested methods (rows 1, 2, 3)
        best_indices: dict[str, int] = {}
        if d.controlled:
            # MSE (min)
            mses = [(r, row_defs[r][1]["MSE"]) for r in (1, 2, 3) if row_defs[r][1] is not None]
            if mses:
                best_indices["MSE"] = min(mses, key=lambda x: x[1])[0]

            # PSNR (max, ignoring inf from ref)
            psnrs = [(r, row_defs[r][1]["PSNR"]) for r in (1, 2, 3) if row_defs[r][1] is not None and row_defs[r][1]["PSNR"] != float("inf")]
            if psnrs:
                best_indices["PSNR"] = max(psnrs, key=lambda x: x[1])[0]

            # SSIM (max)
            ssims = [(r, row_defs[r][1]["SSIM"]) for r in (1, 2, 3) if row_defs[r][1] is not None]
            if ssims:
                best_indices["SSIM"] = max(ssims, key=lambda x: x[1])[0]

            # MAE (min)
            maes = [(r, row_defs[r][1]["MAE"]) for r in (1, 2, 3) if row_defs[r][1] is not None and "MAE" in row_defs[r][1]]
            if maes:
                best_indices["MAE"] = min(maes, key=lambda x: x[1])[0]

        # Time (min)
        times = [(r, row_defs[r][2]) for r in (2, 3) if row_defs[r][2] is not None]
        if times:
            best_indices["Time"] = min(times, key=lambda x: x[1])[0]

        highlight_brush = QColor("#eff6ff")
        highlight_color = QColor("#1d4ed8")

        for r_idx, (method, metrics, exec_time) in enumerate(row_defs):
            # Column 0: Method
            method_item = QTableWidgetItem(f"  {method}")
            method_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.table.setItem(r_idx, 0, method_item)

            if not d.controlled and r_idx > 0:
                for c_idx in (1, 2, 3, 4):
                    na_item = QTableWidgetItem("N/A")
                    na_item.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r_idx, c_idx, na_item)
            elif metrics is None:
                for c_idx in (1, 2, 3, 4):
                    dash_item = QTableWidgetItem("—")
                    dash_item.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r_idx, c_idx, dash_item)
            else:
                # Column 1: MSE
                mse_val = metrics.get("MSE", 0.0)
                mse_str = f"{mse_val:.4f}"
                mse_item = QTableWidgetItem(mse_str)
                mse_item.setTextAlignment(Qt.AlignCenter)
                if best_indices.get("MSE") == r_idx:
                    mse_item.setBackground(highlight_brush)
                    mse_item.setForeground(highlight_color)
                    font = mse_item.font()
                    font.setBold(True)
                    mse_item.setFont(font)
                self.table.setItem(r_idx, 1, mse_item)

                # Column 2: PSNR
                psnr_val = metrics.get("PSNR", 0.0)
                psnr_str = format_psnr(psnr_val, is_reference=(r_idx == 0))
                psnr_item = QTableWidgetItem(psnr_str)
                psnr_item.setTextAlignment(Qt.AlignCenter)
                if best_indices.get("PSNR") == r_idx:
                    psnr_item.setBackground(highlight_brush)
                    psnr_item.setForeground(highlight_color)
                    font = psnr_item.font()
                    font.setBold(True)
                    psnr_item.setFont(font)
                self.table.setItem(r_idx, 2, psnr_item)

                # Column 3: SSIM
                ssim_val = metrics.get("SSIM", 0.0)
                ssim_str = f"{ssim_val:.4f}"
                ssim_item = QTableWidgetItem(ssim_str)
                ssim_item.setTextAlignment(Qt.AlignCenter)
                if best_indices.get("SSIM") == r_idx:
                    ssim_item.setBackground(highlight_brush)
                    ssim_item.setForeground(highlight_color)
                    font = ssim_item.font()
                    font.setBold(True)
                    ssim_item.setFont(font)
                self.table.setItem(r_idx, 3, ssim_item)

                # Column 4: MAE
                mae_val = metrics.get("MAE", 0.0)
                mae_str = f"{mae_val:.4f}"
                mae_item = QTableWidgetItem(mae_str)
                mae_item.setTextAlignment(Qt.AlignCenter)
                if best_indices.get("MAE") == r_idx:
                    mae_item.setBackground(highlight_brush)
                    mae_item.setForeground(highlight_color)
                    font = mae_item.font()
                    font.setBold(True)
                    mae_item.setFont(font)
                self.table.setItem(r_idx, 4, mae_item)

            # Column 5: Time (s)
            time_str = "—" if exec_time is None else f"{exec_time:.4f}"
            time_item = QTableWidgetItem(time_str)
            time_item.setTextAlignment(Qt.AlignCenter)
            if best_indices.get("Time") == r_idx:
                time_item.setBackground(highlight_brush)
                time_item.setForeground(highlight_color)
                font = time_item.font()
                font.setBold(True)
                time_item.setFont(font)
            self.table.setItem(r_idx, 5, time_item)

    def _plot_metrics(self):
        """Draw 3 grouped metric subplots (PSNR, SSIM, MAE) for the three methods."""
        fig = self.canvas.figure
        fig.clear()

        d = self.state.data
        has_metrics = (
            d.controlled
            and d.original is not None
            and (d.inverse_metrics is not None or d.wiener_metrics is not None or self.degraded_metrics is not None)
        )

        if not has_metrics:
            ax = fig.add_subplot(111)
            ax.set_facecolor("#ffffff")
            fig.patch.set_facecolor("#ffffff")
            msg = (
                "Ground-truth reference unavailable in real-blurred mode\n(Quantitative metrics are N/A)"
                if not d.controlled
                else "Run comparison with ground-truth reference\nto generate performance chart"
            )
            ax.text(
                0.5, 0.5,
                msg,
                ha="center", va="center", color="#94a3b8", fontsize=10,
                transform=ax.transAxes
            )
            ax.axis("off")
            self.canvas.draw_idle()
            return

        methods = ["Degraded", "Inverse", "Wiener"]
        colors = ["#f59e0b", "#6366f1", "#2563eb"]

        # Collect metrics
        psnr_vals = [
            self.degraded_metrics.get("PSNR", 0.0) if self.degraded_metrics else 0.0,
            d.inverse_metrics.get("PSNR", 0.0) if d.inverse_metrics else 0.0,
            d.wiener_metrics.get("PSNR", 0.0) if d.wiener_metrics else 0.0,
        ]
        ssim_vals = [
            self.degraded_metrics.get("SSIM", 0.0) if self.degraded_metrics else 0.0,
            d.inverse_metrics.get("SSIM", 0.0) if d.inverse_metrics else 0.0,
            d.wiener_metrics.get("SSIM", 0.0) if d.wiener_metrics else 0.0,
        ]
        mae_vals = [
            self.degraded_metrics.get("MAE", 0.0) if self.degraded_metrics else 0.0,
            d.inverse_metrics.get("MAE", 0.0) if d.inverse_metrics else 0.0,
            d.wiener_metrics.get("MAE", 0.0) if d.wiener_metrics else 0.0,
        ]

        # 3 subplots: PSNR (dB), SSIM, MAE
        axes = fig.subplots(1, 3)
        fig.patch.set_facecolor("#ffffff")

        metrics_data = [
            ("PSNR (dB) ↑", psnr_vals, "{:.1f}", 1.15),
            ("SSIM ↑", ssim_vals, "{:.3f}", 1.18),
            ("MAE ↓", mae_vals, "{:.2f}", 1.2),
        ]

        for ax, (title, vals, fmt, y_mult) in zip(axes, metrics_data):
            ax.set_facecolor("#ffffff")
            bars = ax.bar(methods, vals, color=colors, width=0.55, edgecolor="none")
            ax.set_title(title, fontsize=9.5, fontweight="bold", color="#1e293b", pad=6)
            ax.tick_params(axis="x", labelsize=8, colors="#475569")
            ax.tick_params(axis="y", labelsize=7.5, colors="#64748b")
            ax.grid(axis="y", color="#f1f5f9", linestyle="--", linewidth=0.8)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color("#e2e8f0")
            ax.spines["bottom"].set_color("#e2e8f0")

            # Value labels above bars
            max_v = max(vals) if vals and max(vals) > 0 else 1.0
            ax.set_ylim(0, max_v * y_mult)
            for bar in bars:
                h = bar.get_height()
                if h > 0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0, h + max_v * 0.02,
                        fmt.format(h), ha="center", va="bottom",
                        fontsize=7.5, color="#334155", fontweight="600"
                    )

        fig.tight_layout(pad=1.2)
        self.canvas.draw_idle()
