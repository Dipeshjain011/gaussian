"""DIP Studio — Image Restoration Laboratory Page.

A modern, professional scientific desktop dashboard for frequency-domain
Gaussian blur degradation and inverse / Wiener filtering.
"""
from __future__ import annotations

import os
from pathlib import Path
import numpy as np

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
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
    QVBoxLayout,
    QWidget,
)

from utils.image_utils import to_qimage
from utils.thread_utils import TaskController
from workers.image_worker import load_image_task
from workers.restoration_worker import blur_task, noise_task, restore_task
from .comparison_gallery_card import ImageExpandModal
from .restoration_card import RestorationResultCard
from .restoration_widgets import (
    ActionCardButton,
    ImageDropUploadArea,
    ParamSliderSpinRow,
    WorkflowStepIndicator,
)
from .ui_icons import (
    create_blur_pixmap,
    create_expand_pixmap,
    create_folder_pixmap,
    create_gear_pixmap,
    create_info_circle_pixmap,
    create_noise_pixmap,
    create_reset_pixmap,
    create_wand_pixmap,
    create_wave_pixmap,
)


class RestorationPage(QWidget):
    """Scientific desktop workspace for Gaussian Blur Image Restoration."""

    back_to_dashboard = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.pending_action = ""
        self.pending_path = ""
        self.controller = TaskController(self)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Scroll area for responsive scaling
        scroll = QScrollArea()
        scroll.setObjectName("restorationScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        root_layout.addWidget(scroll)

        content_widget = QWidget()
        content_widget.setObjectName("restorationContent")
        scroll.setWidget(content_widget)

        page_layout = QVBoxLayout(content_widget)
        page_layout.setContentsMargins(20, 14, 20, 18)
        page_layout.setSpacing(12)

        # ---------------------------------------------------------
        # 1. TOP HEADER & BREADCRUMB NAVIGATION
        # ---------------------------------------------------------
        header_container = QWidget()
        header_layout = QVBoxLayout(header_container)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(4)

        breadcrumb_layout = QHBoxLayout()
        breadcrumb_layout.setContentsMargins(0, 0, 0, 0)
        breadcrumb_layout.setSpacing(6)

        self.breadcrumb_home = QPushButton("DIP Studio")
        self.breadcrumb_home.setObjectName("breadcrumbLink")
        self.breadcrumb_home.setCursor(Qt.PointingHandCursor)
        self.breadcrumb_home.clicked.connect(self.back_to_dashboard.emit)
        breadcrumb_layout.addWidget(self.breadcrumb_home)

        breadcrumb_sep = QLabel("›")
        breadcrumb_sep.setObjectName("breadcrumbSep")
        breadcrumb_layout.addWidget(breadcrumb_sep)

        breadcrumb_current = QLabel("Restoration Lab")
        breadcrumb_current.setObjectName("breadcrumbActive")
        breadcrumb_layout.addWidget(breadcrumb_current)
        breadcrumb_layout.addStretch()

        header_layout.addLayout(breadcrumb_layout)

        page_title = QLabel("Image Restoration")
        page_title.setObjectName("pageTitle")
        header_layout.addWidget(page_title)

        page_subtitle = QLabel(
            "Remove blur from degraded images using frequency-domain restoration techniques."
        )
        page_subtitle.setObjectName("pageSubtitle")
        header_layout.addWidget(page_subtitle)

        # Informational Theory Strip
        theory_strip = QFrame()
        theory_strip.setObjectName("restorationTheoryStrip")
        theory_layout = QHBoxLayout(theory_strip)
        theory_layout.setContentsMargins(12, 6, 12, 6)
        theory_layout.setSpacing(10)

        t_icon = QLabel()
        t_icon.setFixedSize(16, 16)
        t_icon.setPixmap(create_info_circle_pixmap(16, "#2563eb"))
        theory_layout.addWidget(t_icon)

        t_text = QLabel(
            "<b>Degradation Model:</b> g(x,y) = h(x,y) * f(x,y) + n(x,y)  ⟷  G(u,v) = H(u,v)F(u,v) + N(u,v)  •  "
            "<b>Inverse Filtering:</b> F̂ = G / H  •  "
            "<b>Wiener Filtering:</b> F̂ = G · [H* / (|H|² + K)]"
        )
        t_text.setObjectName("restorationTheoryText")
        theory_layout.addWidget(t_text, 1)

        header_layout.addWidget(theory_strip)
        page_layout.addWidget(header_container)

        # ---------------------------------------------------------
        # 2. TWO-COLUMN DESKTOP LAYOUT (SETTINGS + PREVIEW)
        # ---------------------------------------------------------
        two_col_layout = QHBoxLayout()
        two_col_layout.setSpacing(12)

        # =========================================================
        # LEFT COLUMN: INPUT & DEGRADATION SETTINGS
        # =========================================================
        self.settings_card = QFrame()
        self.settings_card.setObjectName("settingsCard")
        settings_layout = QVBoxLayout(self.settings_card)
        settings_layout.setContentsMargins(16, 12, 16, 14)
        settings_layout.setSpacing(10)

        # Card Title
        set_hdr = QHBoxLayout()
        set_hdr.setSpacing(8)
        gear_icon = QLabel()
        gear_icon.setFixedSize(16, 16)
        gear_icon.setPixmap(create_gear_pixmap(16, "#2563eb"))
        set_hdr.addWidget(gear_icon)

        set_title_col = QVBoxLayout()
        set_title_col.setSpacing(1)
        card_title = QLabel("Input & Degradation Settings")
        card_title.setObjectName("settingsCardTitle")
        set_title_col.addWidget(card_title)
        card_sub = QLabel("Configure image mode, input observation, and restoration parameters.")
        card_sub.setObjectName("cardSubTitle")
        set_title_col.addWidget(card_sub)
        set_hdr.addLayout(set_title_col)
        set_hdr.addStretch()
        settings_layout.addLayout(set_hdr)

        # Mode row: Mode selector + Choose / Clear buttons
        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)

        mode_lbl = QLabel("Image Mode")
        mode_lbl.setObjectName("formFieldLabel")
        mode_row.addWidget(mode_lbl)

        self.mode = QComboBox()
        self.mode.setObjectName("modeSelector")
        self.mode.addItems(["Synthetic (sharp reference)", "Real blurred (no reference)"])
        self.mode.setToolTip(
            "Synthetic mode retains a sharp reference for metrics. Real blurred mode treats loaded file as observation."
        )
        self.mode.setFixedHeight(30)
        mode_row.addWidget(self.mode, 2)

        self.choose = QPushButton("Choose Image")
        self.choose.setObjectName("chooseImageBtn")
        self.choose.setCursor(Qt.PointingHandCursor)
        self.choose.setIcon(QIcon(create_folder_pixmap(13, "#1d4ed8")))
        self.choose.setFixedHeight(30)
        mode_row.addWidget(self.choose)

        self.clear = QPushButton("Clear")
        self.clear.setObjectName("clearBtn")
        self.clear.setCursor(Qt.PointingHandCursor)
        self.clear.setFixedHeight(30)
        mode_row.addWidget(self.clear)

        settings_layout.addLayout(mode_row)

        # Drag & drop upload area
        self.upload_area = ImageDropUploadArea()
        self.upload_area.chooseRequested.connect(self.load_image)
        self.upload_area.clearRequested.connect(self.clear_all)
        self.upload_area.fileDropped.connect(self.load_image_from_path)
        settings_layout.addWidget(self.upload_area)

        # Mode Info Strip
        self.info_strip = QFrame()
        self.info_strip.setObjectName("infoStrip")
        info_layout = QHBoxLayout(self.info_strip)
        info_layout.setContentsMargins(10, 6, 10, 6)
        info_layout.setSpacing(8)

        info_icon = QLabel()
        info_icon.setFixedSize(14, 14)
        info_icon.setPixmap(create_info_circle_pixmap(14, "#2563eb"))
        info_icon.setAlignment(Qt.AlignTop)
        info_layout.addWidget(info_icon)

        self.model_note = QLabel(
            "Synthetic mode creates a known Gaussian degradation using this exact PSF. "
            "In real-image mode, the loaded file is already the observation; no blur is added. "
            "Restoration quality depends on how closely the assumed Gaussian PSF matches the actual blur."
        )
        self.model_note.setObjectName("infoStripText")
        self.model_note.setWordWrap(True)
        info_layout.addWidget(self.model_note, 1)
        settings_layout.addWidget(self.info_strip)

        # Advanced Parameters Section Header
        adv_hdr = QHBoxLayout()
        adv_hdr.setSpacing(6)
        lbl_adv = QLabel("Advanced Parameter Controls")
        lbl_adv.setObjectName("subSectionHeading")
        adv_hdr.addWidget(lbl_adv)
        adv_hdr.addStretch()

        self.btn_reset_params = QPushButton("Reset Defaults")
        self.btn_reset_params.setObjectName("resetParamsBtn")
        self.btn_reset_params.setCursor(Qt.PointingHandCursor)
        self.btn_reset_params.setToolTip("Reset all parameters to default values")
        self.btn_reset_params.clicked.connect(self.reset_parameters)
        adv_hdr.addWidget(self.btn_reset_params)
        settings_layout.addLayout(adv_hdr)

        # Two-column parameter grid
        params_grid = QHBoxLayout()
        params_grid.setSpacing(16)

        # Column 1 (Left): Kernel, Sigma, Noise
        p_left_col = QVBoxLayout()
        p_left_col.setSpacing(8)

        # Kernel combo row
        k_row = QVBoxLayout()
        k_row.setSpacing(2)
        k_title = QLabel("Assumed Gaussian kernel")
        k_title.setObjectName("paramLabelTitle")
        k_title.setToolTip("Size of the square convolution kernel (odd integer, e.g. 15x15)")
        k_row.addWidget(k_title)

        self.kernel = QComboBox()
        self.kernel.setObjectName("kernelSelector")
        self.kernel.addItems(["3", "5", "7", "9", "11", "15", "21"])
        self.kernel.setCurrentText("15")
        self.kernel.setFixedHeight(28)
        k_row.addWidget(self.kernel)
        p_left_col.addLayout(k_row)

        # Synchronized Sigma
        self.param_sigma = ParamSliderSpinRow(
            title="Assumed sigma (σ)",
            min_val=0.1,
            max_val=10.0,
            step=0.1,
            default_val=3.0,
            decimals=2,
            unit="px",
            tooltip="Standard deviation of the Gaussian blur point spread function (PSF)",
        )
        self.sigma = self.param_sigma.spinbox  # Preserve exact attribute for tests
        p_left_col.addWidget(self.param_sigma)

        # Synchronized Noise
        self.param_noise = ParamSliderSpinRow(
            title="Synthetic noise level",
            min_val=0.0,
            max_val=1.0,
            step=0.01,
            default_val=0.0,
            decimals=3,
            tooltip="Standard deviation of additive zero-mean Gaussian noise",
        )
        self.noise = self.param_noise.spinbox  # Preserve exact attribute for tests
        p_left_col.addWidget(self.param_noise)

        params_grid.addLayout(p_left_col, 1)

        # Column 2 (Right): Threshold, Wiener K
        p_right_col = QVBoxLayout()
        p_right_col.setSpacing(8)

        # Synchronized Threshold
        self.param_threshold = ParamSliderSpinRow(
            title="Inverse H relative threshold",
            min_val=0.001,
            max_val=0.5,
            step=0.005,
            default_val=0.08,
            decimals=4,
            tooltip="Transfer-function cutoff ratio. Suppresses noise amplification where |H| is near zero.",
        )
        self.threshold = self.param_threshold.spinbox  # Preserve exact attribute for tests
        p_right_col.addWidget(self.param_threshold)

        # Synchronized Wiener K
        self.param_wiener_k = ParamSliderSpinRow(
            title="Wiener K (N/S approximation)",
            min_val=0.000001,
            max_val=1.0,
            step=0.005,
            default_val=0.03,
            decimals=6,
            tooltip="Constant noise-to-signal power ratio regularization parameter K.",
        )
        self.wiener_k = self.param_wiener_k.spinbox  # Preserve exact attribute for tests
        p_right_col.addWidget(self.param_wiener_k)

        params_grid.addLayout(p_right_col, 1)
        settings_layout.addLayout(params_grid)

        two_col_layout.addWidget(self.settings_card, 5)

        # =========================================================
        # RIGHT COLUMN: IMAGE PREVIEW & METADATA
        # =========================================================
        self.preview_card = QFrame()
        self.preview_card.setObjectName("previewCard")
        preview_layout = QVBoxLayout(self.preview_card)
        preview_layout.setContentsMargins(16, 12, 16, 14)
        preview_layout.setSpacing(10)

        # Header with actions
        prev_hdr = QHBoxLayout()
        prev_hdr.setSpacing(8)

        p_icon = QLabel()
        p_icon.setFixedSize(16, 16)
        p_icon.setPixmap(create_wand_pixmap(16, "#2563eb"))
        prev_hdr.addWidget(p_icon)

        p_title_col = QVBoxLayout()
        p_title_col.setSpacing(1)
        p_title = QLabel("Image Preview")
        p_title.setObjectName("settingsCardTitle")
        p_title_col.addWidget(p_title)
        p_sub = QLabel("Current source image & metadata inspection.")
        p_sub.setObjectName("cardSubTitle")
        p_title_col.addWidget(p_sub)
        prev_hdr.addLayout(p_title_col)
        prev_hdr.addStretch()

        # Reset Views Button
        self.btn_reset_views = QPushButton("Reset Views")
        self.btn_reset_views.setObjectName("resetViewsBtn")
        self.btn_reset_views.setIcon(QIcon(create_reset_pixmap(12, "#64748b")))
        self.btn_reset_views.setCursor(Qt.PointingHandCursor)
        self.btn_reset_views.setToolTip("Reset zoom and pan across all image views")
        self.btn_reset_views.clicked.connect(self.reset_views)
        prev_hdr.addWidget(self.btn_reset_views)

        # Fullscreen / Expand Button
        self.btn_expand_preview = QPushButton("⛶")
        self.btn_expand_preview.setObjectName("expandBtn")
        self.btn_expand_preview.setFixedSize(28, 28)
        self.btn_expand_preview.setCursor(Qt.PointingHandCursor)
        self.btn_expand_preview.setToolTip("Inspect preview image at full resolution")
        self.btn_expand_preview.clicked.connect(self.expand_preview)
        prev_hdr.addWidget(self.btn_expand_preview)

        preview_layout.addLayout(prev_hdr)

        # Large Preview Viewport Area (using an embedded RestorationResultCard)
        self.preview_display = RestorationResultCard(
            "Loaded Observation Preview",
            "Drag & drop an image or click Choose Image to display."
        )
        self.preview_display.setMinimumHeight(220)
        preview_layout.addWidget(self.preview_display, 1)

        # Image Metadata Panel (Chips / Table)
        self.metadata_card = QFrame()
        self.metadata_card.setObjectName("imageMetadataCard")
        meta_layout = QGridLayout(self.metadata_card)
        meta_layout.setContentsMargins(12, 10, 12, 10)
        meta_layout.setHorizontalSpacing(16)
        meta_layout.setVerticalSpacing(4)

        # Meta Items: Filename, Dimensions, Channels, Type, File Size
        self.meta_labels = {}
        items = [
            ("File Name", "meta_filename", 0, 0),
            ("Dimensions", "meta_dims", 0, 1),
            ("Color Space", "meta_channels", 0, 2),
            ("Data Type", "meta_dtype", 1, 0),
            ("File Size", "meta_size", 1, 1),
            ("Reference", "meta_ref", 1, 2),
        ]
        for title, key, r, c in items:
            col_box = QVBoxLayout()
            col_box.setSpacing(1)
            t_lbl = QLabel(title)
            t_lbl.setObjectName("metaItemTitle")
            col_box.addWidget(t_lbl)

            v_lbl = QLabel("—")
            v_lbl.setObjectName("metaItemValue")
            col_box.addWidget(v_lbl)
            meta_layout.addLayout(col_box, r, c)
            self.meta_labels[key] = v_lbl

        preview_layout.addWidget(self.metadata_card)
        two_col_layout.addWidget(self.preview_card, 4)

        page_layout.addLayout(two_col_layout)

        # ---------------------------------------------------------
        # 3. FULL-WIDTH RESTORATION WORKFLOW CARD
        # ---------------------------------------------------------
        self.workflow_card = QFrame()
        self.workflow_card.setObjectName("restorationWorkflowCard")
        wf_layout = QVBoxLayout(self.workflow_card)
        wf_layout.setContentsMargins(16, 12, 16, 14)
        wf_layout.setSpacing(10)

        # Workflow Header
        wf_hdr = QHBoxLayout()
        wf_hdr.setSpacing(8)
        flow_icon = QLabel()
        flow_icon.setFixedSize(16, 16)
        flow_icon.setPixmap(create_wand_pixmap(16, "#2563eb"))
        wf_hdr.addWidget(flow_icon)

        wf_title_col = QVBoxLayout()
        wf_title_col.setSpacing(1)
        wf_title = QLabel("Restoration Workflow")
        wf_title.setObjectName("settingsCardTitle")
        wf_title_col.addWidget(wf_title)
        wf_sub = QLabel("Execute degradation and restoration pipeline step-by-step.")
        wf_sub.setObjectName("cardSubTitle")
        wf_title_col.addWidget(wf_sub)
        wf_hdr.addLayout(wf_title_col)
        wf_hdr.addStretch()
        wf_layout.addLayout(wf_hdr)

        # Horizontal 4-Step Indicator
        self.step_indicator = WorkflowStepIndicator()
        wf_layout.addWidget(self.step_indicator)

        # Action Buttons (4 Prominent Cards)
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(10)

        self.blur_btn = ActionCardButton(
            title="Apply Gaussian Blur",
            subtitle="Blur image with Gaussian kernel",
            icon_pixmap=create_blur_pixmap(18, "#ffffff"),
            theme_color="#2563eb",
            hover_color="#1d4ed8",
        )
        self.noise_btn = ActionCardButton(
            title="Apply Noise",
            subtitle="Add synthetic noise",
            icon_pixmap=create_noise_pixmap(18, "#ffffff"),
            theme_color="#7c3aed",
            hover_color="#6d28d9",
        )
        self.inverse_btn = ActionCardButton(
            title="Restore with Inverse Filter",
            subtitle="Frequency-domain restoration",
            icon_pixmap=create_wand_pixmap(18, "#ffffff"),
            theme_color="#0d9488",
            hover_color="#0f766e",
        )
        self.wiener_btn = ActionCardButton(
            title="Restore with Wiener Filter",
            subtitle="Wiener filtering (N/S approximation)",
            icon_pixmap=create_wave_pixmap(18, "#ffffff"),
            theme_color="#ea580c",
            hover_color="#c2410c",
        )

        actions_layout.addWidget(self.blur_btn, 1)
        actions_layout.addWidget(self.noise_btn, 1)
        actions_layout.addWidget(self.inverse_btn, 1)
        actions_layout.addWidget(self.wiener_btn, 1)
        wf_layout.addLayout(actions_layout)

        self.action_buttons = (
            self.choose,
            self.clear,
            self.blur_btn,
            self.noise_btn,
            self.inverse_btn,
            self.wiener_btn,
        )

        # Status Strip & Progress Bar
        self.status_strip = QFrame()
        self.status_strip.setObjectName("statusStrip")
        status_layout = QHBoxLayout(self.status_strip)
        status_layout.setContentsMargins(12, 6, 12, 6)
        status_layout.setSpacing(10)

        status_icon = QLabel()
        status_icon.setFixedSize(14, 14)
        status_icon.setPixmap(create_info_circle_pixmap(14, "#64748b"))
        status_layout.addWidget(status_icon)

        self.status_label = QLabel("No image selected — choose an image to begin")
        self.status_label.setObjectName("statusStripText")
        self.status_label.setWordWrap(True)
        status_layout.addWidget(self.status_label, 1)
        self.details = self.status_label  # backward compatibility alias

        self.progress = QProgressBar()
        self.progress.setObjectName("restoreProgressBar")
        self.progress.setFixedHeight(12)
        self.progress.setFixedWidth(160)
        self.progress.hide()
        status_layout.addWidget(self.progress)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.setFixedHeight(24)
        self.cancel_btn.hide()
        self.cancel_btn.clicked.connect(self.controller.cancel)
        status_layout.addWidget(self.cancel_btn)

        wf_layout.addWidget(self.status_strip)

        # Four Horizontal Result Cards
        cards_layout = QHBoxLayout()
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setSpacing(10)

        self.original_card = RestorationResultCard(
            "Original / Input",
            "Choose an image to display the original input."
        )
        self.degraded_card = RestorationResultCard(
            "Blurred / Degraded",
            "Apply Gaussian blur to view the degraded image."
        )
        self.inverse_card = RestorationResultCard(
            "Inverse Filter Result",
            'Click "Restore with Inverse Filter" to view the result.'
        )
        self.wiener_card = RestorationResultCard(
            "Wiener Filter Result",
            'Click "Restore with Wiener Filter" to view the result.'
        )

        # Backward compatibility aliases
        self.original_panel = self.original_card
        self.degraded_panel = self.degraded_card
        self.inverse_panel = self.inverse_card
        self.wiener_panel = self.wiener_card

        cards_layout.addWidget(self.original_card, 1)
        cards_layout.addWidget(self.degraded_card, 1)
        cards_layout.addWidget(self.inverse_card, 1)
        cards_layout.addWidget(self.wiener_card, 1)

        wf_layout.addLayout(cards_layout)
        page_layout.addWidget(self.workflow_card)

        # ---------------------------------------------------------
        # 4. SIGNALS & CONTROLLER WIRING
        # ---------------------------------------------------------
        self.choose.clicked.connect(self.load_image)
        self.clear.clicked.connect(self.clear_all)
        self.mode.currentIndexChanged.connect(self.mode_changed)
        self.blur_btn.clicked.connect(self.apply_blur)
        self.noise_btn.clicked.connect(self.apply_noise)
        self.inverse_btn.clicked.connect(lambda: self.run_restore("inverse"))
        self.wiener_btn.clicked.connect(lambda: self.run_restore("wiener"))

        self.controller.progress.connect(self.on_progress)
        self.controller.result.connect(self.on_result)
        self.controller.error.connect(self.on_error)
        self.controller.cancelled.connect(
            lambda: self.state.message.emit("Processing cancelled.")
        )
        self.controller.busy_changed.connect(self.set_busy)
        self.state.changed.connect(self.refresh)

    def start(self, action: str, task):
        self.pending_action = action
        self.controller.start(task)

    def set_busy(self, busy: bool):
        for b in self.action_buttons:
            b.setEnabled(not busy)
        self.progress.setVisible(busy)
        self.cancel_btn.setVisible(busy)
        if not busy:
            self.progress.setValue(0)
            if self.mode.currentIndex() == 1:
                self.blur_btn.setEnabled(False)

    def on_progress(self, value: int, message: str):
        self.progress.setValue(value)
        self.state.message.emit(message)

    def on_error(self, message: str):
        QMessageBox.warning(self, "Unable to process image", message)
        self.state.message.emit("Operation failed. Please check the input and try again.")
        self.status_label.setText(f"Error: {message}")

    def load_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose image",
            "",
            "Images (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)"
        )
        if path:
            self.load_image_from_path(path)

    def load_image_from_path(self, path: str):
        """Load an image file from a local path."""
        if not os.path.exists(path):
            return
        self.pending_path = path
        self.start("load", load_image_task(path, 2048))

    def reset_parameters(self):
        """Reset all parameters to standard defaults."""
        self.kernel.setCurrentText("15")
        self.param_sigma.setValue(3.0)
        self.param_noise.setValue(0.0)
        self.param_threshold.setValue(0.08)
        self.param_wiener_k.setValue(0.03)
        self.state.notify("Parameters reset to defaults")

    def reset_views(self):
        """Reset zoom and scale across all result viewports."""
        for card in (self.preview_display, self.original_card, self.degraded_card, self.inverse_card, self.wiener_card):
            if hasattr(card, "fit_to_window"):
                card.fit_to_window()
        self.state.notify("All image views fitted to screen")

    def expand_preview(self):
        """Open high-resolution modal inspector for current preview image."""
        d = self.state.data
        img = d.original if d.controlled else d.degraded
        if img is not None:
            dlg = ImageExpandModal(img, "Observation Preview", self.window())
            dlg.exec()
        else:
            QMessageBox.information(self, "No Image", "Load an image first to inspect at full resolution.")

    def apply_blur(self):
        d = self.state.data
        if d.original is None:
            return self.on_error("Choose an image first.")
        if not d.controlled:
            return self.on_error("Use Controlled Experiment mode to create Gaussian blur.")
        d.kernel_size = int(self.kernel.currentText())
        d.sigma = self.sigma.value()
        d.noise = 0
        self.start("blur", blur_task(d.original, d.kernel_size, d.sigma))

    def apply_noise(self):
        d = self.state.data
        if d.degraded is None:
            return self.on_error("Create or load a degraded image first.")
        d.noise = self.noise.value()
        self.start("noise", noise_task(d.degraded, d.noise))

    def run_restore(self, method: str):
        d = self.state.data
        if d.degraded is None:
            return self.on_error("Create or load a degraded image first.")
        kernel = int(self.kernel.currentText())
        sigma = self.sigma.value()
        if d.controlled:
            if d.otf is not None and (kernel != d.kernel_size or abs(sigma - d.sigma) > 1e-9):
                QMessageBox.information(
                    self,
                    "PSF differs from synthetic blur",
                    f"The current degraded image was generated with kernel {d.kernel_size} and "
                    f"sigma {d.sigma:.3g}. Restore will use that exact PSF. Apply Gaussian Blur again "
                    "to generate a new observation with the selected parameters."
                )
            kernel = d.kernel_size
            sigma = d.sigma
        else:
            d.otf = None
            d.kernel_size = kernel
            d.sigma = sigma

        p = self.threshold.value() if method == "inverse" else self.wiener_k.value()
        self.start(
            method,
            restore_task(method, d.degraded, d.original, d.controlled, kernel, sigma, p, d.otf, d.noise)
        )

    def on_result(self, result):
        d = self.state.data
        if isinstance(result, dict) and "original_shape" in result:
            a = "load"
        elif isinstance(result, dict) and "method" in result:
            a = result["method"]
        elif isinstance(result, dict) and "degraded" in result and "otf" in result:
            a = "blur"
        elif isinstance(result, np.ndarray):
            a = "noise"
        else:
            a = self.pending_action

        if a == "load":
            d.path = self.pending_path
            d.original = result["image"]
            d.controlled = (self.mode.currentIndex() == 0)
            d.degraded = None if d.controlled else d.original.copy()
            d.otf = None
            d.kernel_size = int(self.kernel.currentText())
            d.sigma = self.sigma.value()
            d.noise = 0
            if result["original_shape"][:2] != d.original.shape[:2]:
                QMessageBox.information(
                    self,
                    "Large image detected",
                    f"A {result['original_shape'][1]} × {result['original_shape'][0]} image was loaded as a "
                    f"{d.original.shape[1]} × {d.original.shape[0]} working copy. The source file was not modified."
                )
        elif a == "blur":
            d.degraded = result["degraded"]
            d.otf = result["otf"]
        elif a == "noise":
            d.degraded = result
        else:
            setattr(d, a, result["image"])
            setattr(d, f"{a}_response", result["response"])
            setattr(d, f"{a}_time", result["time"])
            setattr(d, f"{a}_metrics", result["metrics"])
            d.otf = result["otf"]
            d.last_restoration_method = a

        if a in ("load", "blur", "noise"):
            d.inverse = d.wiener = None
            d.inverse_metrics = d.wiener_metrics = None
            d.inverse_response = d.wiener_response = None
            d.last_restoration_method = None

        msg_map = {
            "load": "Image loaded successfully",
            "blur": "Gaussian blur applied",
            "noise": "Gaussian noise applied",
            "inverse": "Inverse filtering completed",
            "wiener": "Wiener filtering completed",
        }
        self.state.notify(msg_map.get(a, "Operation completed"))

    def mode_changed(self):
        if self.controller.busy:
            return
        d = self.state.data
        d.controlled = (self.mode.currentIndex() == 0)
        d.otf = None
        d.kernel_size = int(self.kernel.currentText())
        d.sigma = self.sigma.value()
        d.noise = 0
        if d.original is not None:
            d.degraded = None if d.controlled else d.original.copy()
            d.inverse = d.wiener = None
            d.inverse_metrics = d.wiener_metrics = None
            d.inverse_response = d.wiener_response = None
            d.last_restoration_method = None

        if d.controlled:
            self.blur_btn.setEnabled(True)
            self.model_note.setText(
                "Synthetic mode creates a known Gaussian degradation using this exact PSF. "
                "In real-image mode, the loaded file is already the observation; no blur is added. "
                "Restoration quality depends on how closely the assumed Gaussian PSF matches the actual blur."
            )
        else:
            self.blur_btn.setEnabled(False)
            self.model_note.setText(
                "Real blurred mode treats the loaded file as the already-blurred observation; no blur is added. "
                "Its sharp original is unknown; results depend on how closely this assumed Gaussian PSF matches the actual blur."
            )
        self.state.notify("Restoration mode changed; degradation model reset")

    def clear_all(self):
        from .state import ProjectData
        self.state.data = ProjectData()
        self.state.notify("Project cleared — choose an image to begin")

    def refresh(self):
        d = self.state.data
        if d.controlled:
            self.original_card.set_title("Original / Input")
            self.degraded_card.set_title("Blurred / Degraded")
            self.original_card.set_image(d.original)
            self.degraded_card.set_image(d.degraded)
            self.blur_btn.setEnabled(True and not self.controller.busy)
            self.preview_display.set_image(d.original)
        else:
            self.original_card.set_title("Sharp Reference Unavailable")
            self.original_card.set_image(None)
            self.degraded_card.set_title("Loaded Blurred Observation")
            self.degraded_card.set_image(d.degraded)
            self.blur_btn.setEnabled(False)
            self.preview_display.set_image(d.degraded)

        # Update Restored Cards with Metrics
        self.inverse_card.set_image(d.inverse)
        self.wiener_card.set_image(d.wiener)

        if d.inverse_metrics:
            psnr = d.inverse_metrics.get("PSNR", 0.0)
            ssim = d.inverse_metrics.get("SSIM", 0.0)
            self.inverse_card.set_title(f"Inverse Filter (PSNR: {psnr:.2f} dB • SSIM: {ssim:.3f})")
        else:
            self.inverse_card.set_title("Inverse Filter Result")

        if d.wiener_metrics:
            psnr = d.wiener_metrics.get("PSNR", 0.0)
            ssim = d.wiener_metrics.get("SSIM", 0.0)
            self.wiener_card.set_title(f"Wiener Filter (PSNR: {psnr:.2f} dB • SSIM: {ssim:.3f})")
        else:
            self.wiener_card.set_title("Wiener Filter Result")

        # Update Workflow Step Indicator
        self.step_indicator.update_from_project_data(d)

        # Update Upload Drop Area & Metadata Chips
        if d.original is None:
            self.upload_area.set_empty_state()
            self.status_label.setText("No image selected — choose an image to begin")
            for k in self.meta_labels:
                self.meta_labels[k].setText("—")
            return

        self.upload_area.set_loaded_state(d.path, d.original)

        h, w = d.original.shape[:2]
        channels = 1 if d.original.ndim == 2 else d.original.shape[2]
        size_kb = os.path.getsize(d.path) / 1024 if d.path and os.path.exists(d.path) else 0
        name = Path(d.path).name if d.path else "In-memory Image"
        dtype_str = str(d.original.dtype)
        ref_status = "Available (Synthetic)" if d.controlled else "Unavailable (Real)"
        color_space = "RGB (3 channels)" if channels == 3 else f"Grayscale ({channels} ch)"

        self.meta_labels["meta_filename"].setText(name)
        self.meta_labels["meta_dims"].setText(f"{w} × {h} px")
        self.meta_labels["meta_channels"].setText(color_space)
        self.meta_labels["meta_dtype"].setText(f"{dtype_str}")
        self.meta_labels["meta_size"].setText(f"{size_kb:.1f} KB" if size_kb > 0 else "—")
        self.meta_labels["meta_ref"].setText(ref_status)

        self.status_label.setText(
            f"{name}  •  {w} × {h}  •  {color_space}  •  {size_kb:.1f} KB  •  Ground truth: {ref_status}"
        )
