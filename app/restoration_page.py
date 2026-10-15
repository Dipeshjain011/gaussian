"""DIP Studio — Image Restoration Laboratory Page.

A minimal, organized, and scientific interface for frequency-domain
Gaussian blur degradation and inverse / Wiener filtering.
"""
from __future__ import annotations

import os
from pathlib import Path
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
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

from utils.thread_utils import TaskController
from workers.image_worker import load_image_task
from workers.restoration_worker import blur_task, noise_task, restore_task
from .restoration_card import RestorationResultCard
from .ui_icons import (
    create_folder_pixmap,
    create_gear_pixmap,
    create_info_circle_pixmap,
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
        page_layout.setContentsMargins(20, 12, 20, 16)
        page_layout.setSpacing(10)

        # ---------------------------------------------------------
        # 1. TOP HEADER & BREADCRUMB NAVIGATION
        # ---------------------------------------------------------
        header_container = QWidget()
        header_layout = QVBoxLayout(header_container)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(3)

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

        page_layout.addWidget(header_container)

        # ---------------------------------------------------------
        # 2. INPUT & DEGRADATION SETTINGS PANEL (White Card)
        # ---------------------------------------------------------
        self.settings_card = QFrame()
        self.settings_card.setObjectName("settingsCard")
        card_layout = QVBoxLayout(self.settings_card)
        card_layout.setContentsMargins(14, 10, 14, 10)
        card_layout.setSpacing(8)

        # Title bar with Settings cog icon
        card_header = QHBoxLayout()
        card_header.setSpacing(8)

        settings_icon = QLabel()
        settings_icon.setFixedSize(16, 16)
        settings_icon.setPixmap(create_gear_pixmap(16, "#2563eb"))
        card_header.addWidget(settings_icon)

        card_title = QLabel("Input & Degradation Settings")
        card_title.setObjectName("settingsCardTitle")
        card_header.addWidget(card_title)
        card_header.addStretch()
        card_layout.addLayout(card_header)

        # First row: Mode dropdown + Choose Image + Clear
        mode_row = QHBoxLayout()
        mode_row.setSpacing(10)

        mode_lbl = QLabel("Mode")
        mode_lbl.setObjectName("formFieldLabel")
        mode_row.addWidget(mode_lbl)

        self.mode = QComboBox()
        self.mode.setObjectName("modeSelector")
        self.mode.addItems(["Synthetic (sharp reference)", "Real blurred (no reference)"])
        self.mode.setToolTip(
            "Synthetic mode retains a sharp reference for metrics. Real blurred mode has no ground truth."
        )
        self.mode.setFixedHeight(32)
        mode_row.addWidget(self.mode, 2)

        self.choose = QPushButton("Choose Image")
        self.choose.setObjectName("chooseImageBtn")
        self.choose.setCursor(Qt.PointingHandCursor)
        self.choose.setIcon(QIcon(create_folder_pixmap(14, "#2563eb")))
        self.choose.setFixedHeight(32)
        mode_row.addWidget(self.choose, 1)

        self.clear = QPushButton("Clear")
        self.clear.setObjectName("clearBtn")
        self.clear.setCursor(Qt.PointingHandCursor)
        self.clear.setFixedHeight(32)
        mode_row.addWidget(self.clear)

        card_layout.addLayout(mode_row)

        # Blue info strip
        self.info_strip = QFrame()
        self.info_strip.setObjectName("infoStrip")
        info_layout = QHBoxLayout(self.info_strip)
        info_layout.setContentsMargins(10, 5, 10, 5)
        info_layout.setSpacing(8)

        info_icon = QLabel()
        info_icon.setFixedSize(16, 16)
        info_icon.setPixmap(create_info_circle_pixmap(16, "#2563eb"))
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

        card_layout.addWidget(self.info_strip)

        # Two-column parameters
        params_row = QHBoxLayout()
        params_row.setSpacing(24)

        # Column 1 (Left): Kernel, Sigma, Noise
        left_form = QFormLayout()
        left_form.setSpacing(8)
        left_form.setLabelAlignment(Qt.AlignLeft)

        self.kernel = QComboBox()
        self.kernel.addItems(["3", "5", "7", "9", "11", "15", "21"])
        self.kernel.setCurrentText("15")
        self.kernel.setFixedHeight(30)

        self.sigma = QDoubleSpinBox()
        self.sigma.setRange(0.1, 10.0)
        self.sigma.setValue(3.0)
        self.sigma.setSingleStep(0.1)
        self.sigma.setDecimals(2)
        self.sigma.setFixedHeight(30)

        self.noise = QDoubleSpinBox()
        self.noise.setRange(0.0, 1.0)
        self.noise.setValue(0.0)
        self.noise.setDecimals(3)
        self.noise.setSingleStep(0.01)
        self.noise.setFixedHeight(30)

        for text, wgt in [
            ("Assumed Gaussian kernel", self.kernel),
            ("Assumed sigma (σ)", self.sigma),
            ("Synthetic noise level", self.noise),
        ]:
            lbl = QLabel(text)
            lbl.setObjectName("formFieldLabel")
            left_form.addRow(lbl, wgt)

        params_row.addLayout(left_form, 1)

        # Column 2 (Right): Inverse threshold, Wiener K
        right_form = QFormLayout()
        right_form.setSpacing(8)
        right_form.setLabelAlignment(Qt.AlignLeft)

        self.threshold = QDoubleSpinBox()
        self.threshold.setRange(0.001, 0.5)
        self.threshold.setDecimals(4)
        self.threshold.setValue(0.08)
        self.threshold.setSingleStep(0.005)
        self.threshold.setToolTip(
            "Relative transfer-function cutoff. Larger values suppress more noise but remove more detail."
        )
        self.threshold.setFixedHeight(30)

        self.wiener_k = QDoubleSpinBox()
        self.wiener_k.setRange(0.000001, 1.0)
        self.wiener_k.setDecimals(6)
        self.wiener_k.setValue(0.03)
        self.wiener_k.setSingleStep(0.005)
        self.wiener_k.setToolTip(
            "Constant Wiener N/S regularization approximation. Increase K to suppress noise and ringing."
        )
        self.wiener_k.setFixedHeight(30)

        for text, wgt in [
            ("Inverse H relative threshold", self.threshold),
            ("Wiener K (N/S approximation)", self.wiener_k),
        ]:
            lbl = QLabel(text)
            lbl.setObjectName("formFieldLabel")
            right_form.addRow(lbl, wgt)

        params_row.addLayout(right_form, 1)
        card_layout.addLayout(params_row)

        page_layout.addWidget(self.settings_card)

        # ---------------------------------------------------------
        # 3. RESTORATION ACTION BUTTONS (Horizontal Row)
        # ---------------------------------------------------------
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(8)

        self.blur_btn = QPushButton("Apply Gaussian Blur")
        self.blur_btn.setObjectName("primaryActionButton")
        self.blur_btn.setCursor(Qt.PointingHandCursor)
        self.blur_btn.setFixedHeight(34)

        self.noise_btn = QPushButton("Apply Noise")
        self.noise_btn.setObjectName("secondaryActionButton")
        self.noise_btn.setCursor(Qt.PointingHandCursor)
        self.noise_btn.setFixedHeight(34)

        self.inverse_btn = QPushButton("Restore with Inverse Filter")
        self.inverse_btn.setObjectName("secondaryActionButton")
        self.inverse_btn.setCursor(Qt.PointingHandCursor)
        self.inverse_btn.setFixedHeight(34)

        self.wiener_btn = QPushButton("Restore with Wiener Filter")
        self.wiener_btn.setObjectName("secondaryActionButton")
        self.wiener_btn.setCursor(Qt.PointingHandCursor)
        self.wiener_btn.setFixedHeight(34)

        actions_layout.addWidget(self.blur_btn, 1)
        actions_layout.addWidget(self.noise_btn, 1)
        actions_layout.addWidget(self.inverse_btn, 1)
        actions_layout.addWidget(self.wiener_btn, 1)

        page_layout.addLayout(actions_layout)

        self.action_buttons = (
            self.choose,
            self.clear,
            self.blur_btn,
            self.noise_btn,
            self.inverse_btn,
            self.wiener_btn,
        )

        # ---------------------------------------------------------
        # 4. STATUS STRIP & PROGRESS
        # ---------------------------------------------------------
        self.status_strip = QFrame()
        self.status_strip.setObjectName("statusStrip")
        status_layout = QHBoxLayout(self.status_strip)
        status_layout.setContentsMargins(12, 5, 12, 5)
        status_layout.setSpacing(8)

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
        self.progress.setFixedHeight(14)
        self.progress.setFixedWidth(160)
        self.progress.hide()
        status_layout.addWidget(self.progress)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.setFixedHeight(24)
        self.cancel_btn.hide()
        self.cancel_btn.clicked.connect(self.controller.cancel)
        status_layout.addWidget(self.cancel_btn)

        page_layout.addWidget(self.status_strip)

        # ---------------------------------------------------------
        # 5. FOUR HORIZONTAL RESULT CARDS (Equal Width)
        # ---------------------------------------------------------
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

        page_layout.addLayout(cards_layout, 1)

        # ---------------------------------------------------------
        # 6. SIGNALS & CONTROLLER WIRING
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
            self.pending_path = path
            self.start("load", load_image_task(path, 2048))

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
            # The synthetic observation must always be restored with the same
            # transfer function that generated it. Parameter edits require a new blur.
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
            # Never reuse an OTF from an earlier image or synthetic experiment.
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

        if a in ("load", "blur", "noise"):
            d.inverse = d.wiener = None
            d.inverse_metrics = d.wiener_metrics = None
            d.inverse_response = d.wiener_response = None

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
        else:
            self.original_card.set_title("Sharp Reference Unavailable")
            self.original_card.set_image(None)
            self.degraded_card.set_title("Loaded Blurred Observation")
            self.degraded_card.set_image(d.degraded)
            self.blur_btn.setEnabled(False)

        self.inverse_card.set_image(d.inverse)
        self.wiener_card.set_image(d.wiener)

        if d.original is None:
            self.status_label.setText("No image selected — choose an image to begin")
            return

        h, w = d.original.shape[:2]
        channels = 1 if d.original.ndim == 2 else d.original.shape[2]
        size = os.path.getsize(d.path) / 1024 if d.path and os.path.exists(d.path) else 0
        name = Path(d.path).name if d.path else "Image"
        ref_status = "Ground truth available" if d.controlled else "Ground truth unavailable"
        self.status_label.setText(
            f"{name}  •  {w} × {h}  •  {channels} channel(s)  •  {size:.1f} KB  •  {ref_status}"
        )
