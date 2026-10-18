"""DIP Studio — Experiments & Results Dashboard.

A scientific desktop workspace for running parameter sweeps across blur and noise levels,
evaluating Inverse and Wiener restoration methods, and visualizing numerical metrics and performance curves.
"""
from __future__ import annotations

import logging
from pathlib import Path
import numpy as np
import pandas as pd

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from image_processing.preprocessing import read_image
from utils.thread_utils import TaskController
from visualization.plots import PlotCanvas
from workers.experiment_worker import experiment_task
from .multi_select_dropdown import MultiSelectDropdown
from .ui_icons import (
    create_chart_pixmap,
    create_export_pixmap,
    create_gear_pixmap,
    create_play_pixmap,
    create_stop_pixmap,
    create_table_pixmap,
)

logger = logging.getLogger(__name__)


class NumericTableWidgetItem(QTableWidgetItem):
    """Custom QTableWidgetItem for accurate numerical sorting."""

    def __init__(self, text: str, sort_val: float):
        super().__init__(text)
        self.sort_val = sort_val

    def __lt__(self, other):
        if isinstance(other, NumericTableWidgetItem):
            return self.sort_val < other.sort_val
        return super().__lt__(other)


class ExperimentsPage(QWidget):
    """Scientific desktop workspace for comprehensive restoration parameter experiments."""

    navigate_dashboard = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.controller = TaskController(self)
        self.results_df: pd.DataFrame = pd.DataFrame()
        self._raw_records: list[dict] = []

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Scroll area for responsive scaling
        scroll = QScrollArea()
        scroll.setObjectName("experimentsScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        root_layout.addWidget(scroll)

        content_widget = QWidget()
        content_widget.setObjectName("experimentsContent")
        scroll.setWidget(content_widget)

        page_layout = QVBoxLayout(content_widget)
        page_layout.setContentsMargins(18, 12, 18, 16)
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

        # Breadcrumbs: Home > Experiments & Results
        crumb_layout = QHBoxLayout()
        crumb_layout.setContentsMargins(0, 0, 0, 0)
        crumb_layout.setSpacing(6)

        self.btn_home = QPushButton("Home")
        self.btn_home.setObjectName("crumbLink")
        self.btn_home.setCursor(Qt.PointingHandCursor)
        self.btn_home.clicked.connect(self.navigate_dashboard.emit)
        crumb_layout.addWidget(self.btn_home)

        sep = QLabel("›")
        sep.setObjectName("crumbSep")
        crumb_layout.addWidget(sep)

        crumb_current = QLabel("Experiments & Results")
        crumb_current.setObjectName("crumbCurrent")
        crumb_layout.addWidget(crumb_current)
        crumb_layout.addStretch()

        text_col.addLayout(crumb_layout)

        title_lbl = QLabel("Experiments & Results")
        title_lbl.setObjectName("pageTitle")
        text_col.addWidget(title_lbl)

        sub_lbl = QLabel(
            "Run multiple experiments with different blur and noise levels and compare the performance of restoration methods."
        )
        sub_lbl.setObjectName("pageSubtitle")
        text_col.addWidget(sub_lbl)

        header_layout.addLayout(text_col, 1)
        page_layout.addWidget(header_container)

        # ---------------------------------------------------------
        # 2. EXPERIMENT SETTINGS PANEL
        # ---------------------------------------------------------
        settings_card = QFrame()
        settings_card.setObjectName("experimentSettingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(14, 10, 14, 10)
        settings_layout.setSpacing(8)

        # Header
        settings_hdr = QHBoxLayout()
        settings_hdr.setSpacing(8)
        gear_icon = QLabel()
        gear_icon.setPixmap(create_gear_pixmap(15, "#2563eb"))
        settings_hdr.addWidget(gear_icon)

        hdr_lbl = QLabel("Experiment Settings")
        hdr_lbl.setObjectName("sectionHeaderTitle")
        settings_hdr.addWidget(hdr_lbl)
        settings_hdr.addStretch()
        settings_layout.addLayout(settings_hdr)

        # Controls Row
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(14)

        # Blur Levels Multi-select
        blur_col = QVBoxLayout()
        blur_col.setSpacing(2)
        lbl_blur = QLabel("Blur Levels (σ)")
        lbl_blur.setObjectName("paramLabel")
        self.drop_blur = MultiSelectDropdown(
            title="Select Blur Levels (σ)",
            options=[1, 2, 3, 5, 7, 10],
            default_selected=[1, 2, 3, 5],
            prefix="σ = ",
        )
        blur_col.addWidget(lbl_blur)
        blur_col.addWidget(self.drop_blur)
        ctrl_row.addLayout(blur_col, 1)

        # Noise Levels Multi-select
        noise_col = QVBoxLayout()
        noise_col.setSpacing(2)
        lbl_noise = QLabel("Noise Levels")
        lbl_noise.setObjectName("paramLabel")
        self.drop_noise = MultiSelectDropdown(
            title="Select Noise Levels",
            options=[0, 0.01, 0.03, 0.05, 0.1],
            default_selected=[0, 0.01],
            prefix="n = ",
        )
        noise_col.addWidget(lbl_noise)
        noise_col.addWidget(self.drop_noise)
        ctrl_row.addLayout(noise_col, 1)

        # Action Buttons
        btn_col = QVBoxLayout()
        btn_col.setSpacing(2)
        btn_col.addWidget(QLabel(""))  # Spacing alignment
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_run = QPushButton("  Run Experiment")
        self.btn_run.setObjectName("runExperimentBtn")
        self.btn_run.setIcon(QIcon(create_play_pixmap(12, "#ffffff")))
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.clicked.connect(self.run_experiments)
        btn_row.addWidget(self.btn_run)

        self.btn_cancel = QPushButton("  Cancel Processing")
        self.btn_cancel.setObjectName("cancelExperimentBtn")
        self.btn_cancel.setIcon(QIcon(create_stop_pixmap(11, "#dc2626")))
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_experiments)
        btn_row.addWidget(self.btn_cancel)

        self.btn_save = QPushButton("  Save Graph")
        self.btn_save.setObjectName("saveGraphBtn")
        self.btn_save.setIcon(QIcon(create_export_pixmap(12, "#2563eb")))
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self.save_graph)
        btn_row.addWidget(self.btn_save)

        btn_col.addLayout(btn_row)
        ctrl_row.addLayout(btn_col)

        settings_layout.addLayout(ctrl_row)

        # Progress Strip
        progress_layout = QVBoxLayout()
        progress_layout.setSpacing(3)
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("experimentProgressBar")
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        progress_layout.addWidget(self.progress_bar)

        self.status_lbl = QLabel("Ready · Configure blur and noise parameters and click Run Experiment")
        self.status_lbl.setObjectName("experimentStatusText")
        progress_layout.addWidget(self.status_lbl)

        settings_layout.addLayout(progress_layout)
        page_layout.addWidget(settings_card)

        # ---------------------------------------------------------
        # 3. RESULTS TABLE PANEL
        # ---------------------------------------------------------
        table_card = QFrame()
        table_card.setObjectName("resultsTableCard")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(14, 10, 14, 12)
        table_layout.setSpacing(8)

        # Table Header & Search Filter
        tbl_hdr = QHBoxLayout()
        tbl_hdr.setSpacing(8)
        tbl_icon = QLabel()
        tbl_icon.setPixmap(create_table_pixmap(15, "#2563eb"))
        tbl_hdr.addWidget(tbl_icon)

        tbl_title = QLabel("Results Table")
        tbl_title.setObjectName("sectionHeaderTitle")
        tbl_hdr.addWidget(tbl_title)
        tbl_hdr.addStretch()

        # Search field
        self.search_input = QLineEdit()
        self.search_input.setObjectName("tableSearchInput")
        self.search_input.setPlaceholderText("Search results (method, σ, noise)...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedWidth(230)
        self.search_input.textChanged.connect(self._filter_table)
        tbl_hdr.addWidget(self.search_input)

        table_layout.addLayout(tbl_hdr)

        # Table & Empty State container
        tbl_stack = QWidget()
        tbl_stack_layout = QVBoxLayout(tbl_stack)
        tbl_stack_layout.setContentsMargins(0, 0, 0, 0)
        tbl_stack_layout.setSpacing(0)

        # Table Widget
        self.table = QTableWidget()
        self.table.setObjectName("experimentsMetricsTable")
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(False)  # Enabled after population
        self.table.setMinimumHeight(180)
        self.table.setMaximumHeight(260)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        headers = ["#", "Sigma (σ)", "Noise Level", "Method", "MSE ↓", "PSNR (dB) ↑", "SSIM ↑", "Time (s) ↓"]
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(QHeaderView.Stretch)
        header_view.setHighlightSections(False)

        tbl_stack_layout.addWidget(self.table)

        # Empty State Box
        self.empty_box = QFrame()
        self.empty_box.setObjectName("tableEmptyBox")
        empty_layout = QVBoxLayout(self.empty_box)
        empty_layout.setContentsMargins(16, 24, 16, 24)
        empty_layout.setSpacing(6)
        empty_layout.setAlignment(Qt.AlignCenter)

        empty_icon = QLabel()
        empty_icon.setPixmap(create_table_pixmap(28, "#94a3b8"))
        empty_icon.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(empty_icon)

        empty_title = QLabel("No experiment results yet")
        empty_title.setStyleSheet("font-size: 13px; font-weight: 700; color: #475569;")
        empty_title.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(empty_title)

        empty_desc = QLabel("Select blur and noise levels above and click Run Experiment to evaluate Inverse and Wiener filtering.")
        empty_desc.setStyleSheet("font-size: 11px; color: #94a3b8;")
        empty_desc.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(empty_desc)

        tbl_stack_layout.addWidget(self.empty_box)
        self.empty_box.show()
        self.table.hide()

        table_layout.addWidget(tbl_stack)
        page_layout.addWidget(table_card)

        # ---------------------------------------------------------
        # 4. PERFORMANCE ANALYSIS CHARTS PANEL
        # ---------------------------------------------------------
        chart_card = QFrame()
        chart_card.setObjectName("performanceAnalysisCard")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(14, 10, 14, 10)
        chart_layout.setSpacing(6)

        chart_hdr = QHBoxLayout()
        chart_hdr.setSpacing(8)
        chart_icon = QLabel()
        chart_icon.setPixmap(create_chart_pixmap(15, "#2563eb"))
        chart_hdr.addWidget(chart_icon)

        chart_title = QLabel("Performance Analysis")
        chart_title.setObjectName("sectionHeaderTitle")
        chart_hdr.addWidget(chart_title)
        chart_hdr.addStretch()

        self.chart_status = QLabel("3 charts: PSNR (dB) vs σ • MSE vs σ • SSIM vs σ")
        self.chart_status.setStyleSheet("font-size: 11px; color: #64748b;")
        chart_hdr.addWidget(self.chart_status)

        chart_layout.addLayout(chart_hdr)

        # 3 Side-by-side subplots inside PlotCanvas
        self.canvas = PlotCanvas(1, 3, height=3.0)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.canvas.setFixedHeight(235)
        chart_layout.addWidget(self.canvas)

        self._render_empty_charts()
        page_layout.addWidget(chart_card)

        # Connect TaskController signals
        self.controller.progress.connect(self._on_progress)
        self.controller.result.connect(self._on_result)
        self.controller.error.connect(self._on_error)
        self.controller.cancelled.connect(self._on_cancelled)
        self.controller.busy_changed.connect(self._on_busy)

        # Restore existing experiment data from state if available
        if hasattr(self.state.data, "experiments") and not self.state.data.experiments.empty:
            self._display_results(self.state.data.experiments)

    # ---------------------------------------------------------
    # EXPERIMENT EXECUTION & WORKER WIRING
    # ---------------------------------------------------------
    def _ensure_reference_image(self) -> np.ndarray:
        """Return the active reference image or load the default benchmark flower."""
        d = self.state.data
        if d.original is not None:
            return d.original

        ref_path = Path(__file__).resolve().parent.parent / "assets" / "flower-reference.png"
        if ref_path.exists():
            try:
                img = read_image(str(ref_path))
                d.original = img
                return img
            except Exception as e:
                logger.warning("Could not read flower reference: %s", e)

        # Procedural fallback pattern
        pattern = np.zeros((256, 256, 3), dtype=np.uint8)
        pattern[::32, :] = [210, 220, 240]
        pattern[:, ::32] = [210, 220, 240]
        pattern[64:192, 64:192] = [70, 130, 240]
        d.original = pattern
        return pattern

    def run_experiments(self):
        """Execute selected parameter sweep asynchronously."""
        sigmas = self.drop_blur.selected_values()
        noise_levels = self.drop_noise.selected_values()

        if not sigmas:
            QMessageBox.warning(self, "No Blur Levels Selected", "Please select at least one blur level (σ).")
            return
        if not noise_levels:
            QMessageBox.warning(self, "No Noise Levels Selected", "Please select at least one noise level.")
            return

        image = self._ensure_reference_image()

        self.progress_bar.setValue(0)
        self.status_lbl.setText("Initializing experiment parameters...")
        self.controller.start(
            experiment_task(
                image=image,
                sigmas=sigmas,
                noise_levels=noise_levels,
                kernel_size=15,
                threshold=0.01,
                wiener_k=0.01,
            )
        )

    def cancel_experiments(self):
        """Cancel current processing run safely."""
        self.status_lbl.setText("Cancelling experiment processing...")
        self.controller.cancel()

    def _on_progress(self, val: int, msg: str):
        self.progress_bar.setValue(val)
        self.status_lbl.setText(msg)

    def _on_busy(self, busy: bool):
        self.btn_run.setEnabled(not busy)
        self.drop_blur.setEnabled(not busy)
        self.drop_noise.setEnabled(not busy)
        self.btn_cancel.setEnabled(busy)

    def _on_cancelled(self):
        self.status_lbl.setText("Experiment run cancelled by user. Partial results preserved.")
        self.state.notify("Experiment cancelled")

    def _on_error(self, err_msg: str):
        self.status_lbl.setText("Experiment failed")
        QMessageBox.critical(self, "Experiment Error", f"An error occurred during experiment execution: {err_msg}")

    def _on_result(self, frame: pd.DataFrame):
        """Handle completed experiment dataframe."""
        if frame is None or frame.empty:
            self.status_lbl.setText("No experiment results returned.")
            return

        self.state.data.experiments = frame
        self._display_results(frame)
        self.progress_bar.setValue(100)
        self.status_lbl.setText(f"Completed {len(frame)} experiment evaluations successfully.")
        self.state.notify(f"Experiment completed ({len(frame)} runs)")

    # ---------------------------------------------------------
    # RESULTS TABLE & FILTERING
    # ---------------------------------------------------------
    def _display_results(self, frame: pd.DataFrame):
        """Populate table and plot performance curves from results dataframe."""
        self.results_df = frame
        self.empty_box.hide()
        self.table.show()
        self.btn_save.setEnabled(True)

        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(frame))

        for r, (_, row) in enumerate(frame.iterrows()):
            idx = int(row.get("#", r + 1))
            sigma = float(row.get("Sigma", 0.0))
            noise = float(row.get("Noise", 0.0))
            method = str(row.get("Method", "Inverse"))
            mse = float(row.get("MSE", 0.0))
            psnr = float(row.get("PSNR", 0.0))
            ssim = float(row.get("SSIM", 0.0))
            elapsed = float(row.get("Time", 0.0))

            item_idx = NumericTableWidgetItem(str(idx), idx)
            item_idx.setTextAlignment(Qt.AlignCenter)

            item_sigma = NumericTableWidgetItem(f"{sigma:g}", sigma)
            item_sigma.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            item_noise = NumericTableWidgetItem(f"{noise:g}", noise)
            item_noise.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            item_method = QTableWidgetItem(method)
            item_method.setTextAlignment(Qt.AlignCenter)
            if method == "Inverse":
                item_method.setForeground(QColor("#2563eb"))
                item_method.setFont(QFont("Segoe UI", 9, QFont.Bold))
            else:
                item_method.setForeground(QColor("#ea580c"))
                item_method.setFont(QFont("Segoe UI", 9, QFont.Bold))

            item_mse = NumericTableWidgetItem(f"{mse:.4f}", mse)
            item_mse.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            item_psnr = NumericTableWidgetItem(f"{psnr:.2f} dB", psnr)
            item_psnr.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            item_ssim = NumericTableWidgetItem(f"{ssim:.4f}", ssim)
            item_ssim.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            item_time = NumericTableWidgetItem(f"{elapsed:.3f} s", elapsed)
            item_time.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            for col_idx, item in enumerate([
                item_idx, item_sigma, item_noise, item_method, item_mse, item_psnr, item_ssim, item_time
            ]):
                self.table.setItem(r, col_idx, item)

        self.table.setSortingEnabled(True)
        self._filter_table(self.search_input.text())
        self._render_charts(frame)

    def _filter_table(self, query: str):
        """Filter table rows based on text query (case-insensitive)."""
        q = query.strip().lower()
        row_count = self.table.rowCount()
        for r in range(row_count):
            if not q:
                self.table.setRowHidden(r, False)
                continue
            match = False
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item and q in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(r, not match)

    # ---------------------------------------------------------
    # PERFORMANCE ANALYSIS CHARTS
    # ---------------------------------------------------------
    def _render_empty_charts(self):
        """Display clean empty placeholders for the 3 subplots."""
        self.canvas.figure.clear()
        axes = self.canvas.figure.subplots(1, 3)
        metrics = [
            ("PSNR vs Sigma (σ)", "Sigma (σ)", "PSNR (dB)"),
            ("MSE vs Sigma (σ)", "Sigma (σ)", "MSE"),
            ("SSIM vs Sigma (σ)", "Sigma (σ)", "SSIM"),
        ]
        for ax, (title, xlabel, ylabel) in zip(axes, metrics):
            ax.set_title(title, fontsize=10, fontweight="bold", color="#0f172a", pad=8)
            ax.set_xlabel(xlabel, fontsize=8.5, color="#475569")
            ax.set_ylabel(ylabel, fontsize=8.5, color="#475569")
            ax.text(0.5, 0.5, "No experiment data", ha="center", va="center", color="#94a3b8", fontsize=9, transform=ax.transAxes)
            ax.grid(True, linestyle="--", alpha=0.25)
            ax.tick_params(axis="both", labelsize=8, colors="#64748b")
            for spine in ax.spines.values():
                spine.set_color("#cbd5e1")
        self.canvas.figure.tight_layout()
        self.canvas.draw_idle()

    def _render_charts(self, frame: pd.DataFrame):
        """Plot the 3 performance curves (PSNR, MSE, SSIM vs Sigma) comparing Inverse and Wiener."""
        if frame.empty:
            self._render_empty_charts()
            return

        self.canvas.figure.clear()
        axes = self.canvas.figure.subplots(1, 3)

        chart_specs = [
            ("PSNR vs Sigma (σ)", "PSNR", "PSNR (dB) ↑", True),
            ("MSE vs Sigma (σ)", "MSE", "MSE ↓", False),
            ("SSIM vs Sigma (σ)", "SSIM", "SSIM ↑", True),
        ]

        # Aggregate across selected noise levels by taking the mean per (Method, Sigma)
        agg_df = frame.groupby(["Method", "Sigma"])[["PSNR", "MSE", "SSIM"]].mean().reset_index()

        methods_styling = {
            "Inverse": {"color": "#2563eb", "marker": "o", "label": "Inverse Filter"},
            "Wiener": {"color": "#ea580c", "marker": "s", "label": "Wiener Filter"},
        }

        for ax, (title, metric_key, ylabel, higher_is_better) in zip(axes, chart_specs):
            ax.set_facecolor("#ffffff")
            ax.set_title(title, fontsize=10, fontweight="bold", color="#0f172a", pad=8)
            ax.set_xlabel("Sigma (σ)", fontsize=8.5, color="#475569")
            ax.set_ylabel(ylabel, fontsize=8.5, color="#475569")
            ax.grid(True, linestyle="--", alpha=0.25, color="#94a3b8")
            ax.tick_params(axis="both", labelsize=8, colors="#64748b")

            for spine in ax.spines.values():
                spine.set_color("#cbd5e1")

            for method in ("Inverse", "Wiener"):
                sub = agg_df[agg_df["Method"] == method].sort_values("Sigma")
                if not sub.empty:
                    cfg = methods_styling[method]
                    ax.plot(
                        sub["Sigma"],
                        sub[metric_key],
                        color=cfg["color"],
                        marker=cfg["marker"],
                        linewidth=1.8,
                        markersize=5,
                        label=cfg["label"],
                    )

            legend = ax.legend(loc="best", fontsize=7.5, framealpha=0.9, facecolor="#ffffff", edgecolor="#e2e8f0")
            legend.get_frame().set_boxstyle("square,pad=0.2")

        self.canvas.figure.tight_layout()
        self.canvas.draw_idle()
        self.chart_status.setText(f"Plotted {len(frame)} experiment runs across {frame['Sigma'].nunique()} blur levels")

    def save_graph(self):
        """Export generated performance charts to PNG, PDF, or SVG."""
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Performance Analysis Charts",
            "experiments_performance_analysis.png",
            "PNG Image (*.png);;PDF Document (*.pdf);;SVG Image (*.svg)",
        )
        if path:
            try:
                self.canvas.figure.savefig(path, dpi=200, bbox_inches="tight", facecolor="#ffffff")
                self.state.notify(f"Saved {Path(path).name}")
                QMessageBox.information(self, "Export Successful", f"Charts successfully saved to:\n{path}")
            except Exception as exc:
                logger.exception("Failed to export graph")
                QMessageBox.warning(self, "Save Failed", f"Could not save graph: {exc}")
