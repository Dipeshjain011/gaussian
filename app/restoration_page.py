from __future__ import annotations
import os
from pathlib import Path
from PySide6.QtWidgets import (QComboBox,QDoubleSpinBox,QFileDialog,QFormLayout,QGridLayout,QHBoxLayout,QLabel,QMessageBox,QProgressBar,QPushButton,QScrollArea,QVBoxLayout,QWidget)
from utils.thread_utils import TaskController
from workers.image_worker import load_image_task
from workers.restoration_worker import blur_task,noise_task,restore_task
from .widgets import Card,ImagePanel

class RestorationPage(QWidget):
    def __init__(self,state):
        super().__init__(); self.state=state; self.pending_action=""; self.pending_path=""; self.controller=TaskController(self)
        root=QVBoxLayout(self); title=QLabel("Image Restoration"); title.setObjectName("pageTitle"); root.addWidget(title)
        scroll=QScrollArea(widgetResizable=True); scroll.setFrameShape(QScrollArea.NoFrame); scroll.setHorizontalScrollBarPolicy(__import__("PySide6.QtCore",fromlist=["Qt"]).Qt.ScrollBarAlwaysOff); root.addWidget(scroll); body=QWidget(); scroll.setWidget(body); layout=QVBoxLayout(body); layout.setContentsMargins(8,8,12,12); layout.setSpacing(12)
        controls=Card("Input and degradation controls"); row=QHBoxLayout(); self.mode=QComboBox(); self.mode.addItems(["Synthetic (sharp reference)","Real blurred (no reference)"]); self.mode.setToolTip("Synthetic mode retains a sharp reference for metrics. Real blurred mode has no ground truth."); self.choose=QPushButton("Choose Image"); self.clear=QPushButton("Clear")
        row.addWidget(QLabel("Mode")); row.addWidget(self.mode,1); controls.layout.addLayout(row)
        file_buttons=QHBoxLayout(); file_buttons.addWidget(self.choose); file_buttons.addWidget(self.clear); controls.layout.addLayout(file_buttons)
        form=QFormLayout(); self.kernel=QComboBox(); self.kernel.addItems(["3","5","7","9","11","15","21"]); self.kernel.setCurrentText("15")
        self.sigma=QDoubleSpinBox(); self.sigma.setRange(.1,10); self.sigma.setValue(3); self.sigma.setSingleStep(.1)
        self.noise=QDoubleSpinBox(); self.noise.setRange(0,1); self.noise.setDecimals(3); self.noise.setSingleStep(.01)
        self.threshold=QDoubleSpinBox(); self.threshold.setRange(.001,.5); self.threshold.setDecimals(4); self.threshold.setValue(.08); self.threshold.setToolTip("Relative transfer-function cutoff. Larger values suppress more noise but remove more detail.")
        self.wiener_k=QDoubleSpinBox(); self.wiener_k.setRange(.000001,1); self.wiener_k.setDecimals(6); self.wiener_k.setValue(.03); self.wiener_k.setToolTip("Constant Wiener N/S regularization approximation. Increase K to suppress noise and ringing; detail is reduced.")
        for label,widget in (("Assumed Gaussian kernel",self.kernel),("Assumed sigma (σ)",self.sigma),("Synthetic noise level",self.noise),("Inverse H relative threshold",self.threshold),("Wiener K (N/S approximation)",self.wiener_k)): form.addRow(label,widget)
        self.model_note=QLabel("Synthetic mode creates a known Gaussian degradation using this exact PSF. In real-image mode, the loaded file is already the observation; no blur is added. Restoration quality depends on how closely this assumed Gaussian PSF matches the actual blur."); self.model_note.setWordWrap(True); self.model_note.setObjectName("muted"); controls.layout.addWidget(self.model_note)
        controls.layout.addLayout(form); buttons=QGridLayout(); buttons.setHorizontalSpacing(8); buttons.setVerticalSpacing(8); self.blur_btn=QPushButton("Apply Gaussian\nBlur"); self.noise_btn=QPushButton("Apply Noise"); self.inverse_btn=QPushButton("Restore Using\nInverse Filter"); self.wiener_btn=QPushButton("Restore Using Wiener\nFilter"); self.action_buttons=(self.choose,self.clear,self.blur_btn,self.noise_btn,self.inverse_btn,self.wiener_btn)
        for index,button in enumerate(self.action_buttons[2:]): button.setMinimumHeight(36); buttons.addWidget(button,index//2,index%2)
        buttons.setColumnStretch(0,1); buttons.setColumnStretch(1,1)
        controls.layout.addLayout(buttons); status=QHBoxLayout(); self.progress=QProgressBar(); self.progress.hide(); self.cancel_btn=QPushButton("Cancel Processing"); self.cancel_btn.hide(); self.cancel_btn.clicked.connect(self.controller.cancel); status.addWidget(self.progress,1); status.addWidget(self.cancel_btn); controls.layout.addLayout(status)
        self.details=QLabel("No image selected"); self.details.setObjectName("muted"); self.details.setWordWrap(True); controls.layout.addWidget(self.details); layout.addWidget(controls)
        grid=QGridLayout(); grid.setContentsMargins(0,0,0,0); grid.setHorizontalSpacing(12); grid.setVerticalSpacing(12); self.original_panel=ImagePanel("ORIGINAL / INPUT"); self.degraded_panel=ImagePanel("BLURRED / DEGRADED"); self.inverse_panel=ImagePanel("INVERSE FILTER RESULT"); self.wiener_panel=ImagePanel("WIENER FILTER RESULT")
        for panel,r,c in ((self.original_panel,0,0),(self.degraded_panel,0,1),(self.inverse_panel,1,0),(self.wiener_panel,1,1)): grid.addWidget(panel,r,c)
        grid.setColumnStretch(0,1); grid.setColumnStretch(1,1); grid.setRowStretch(0,1); grid.setRowStretch(1,1)
        layout.addLayout(grid,1); self.choose.clicked.connect(self.load_image); self.clear.clicked.connect(self.clear_all); self.mode.currentIndexChanged.connect(self.mode_changed); self.blur_btn.clicked.connect(self.apply_blur); self.noise_btn.clicked.connect(self.apply_noise); self.inverse_btn.clicked.connect(lambda:self.run_restore("inverse")); self.wiener_btn.clicked.connect(lambda:self.run_restore("wiener"))
        self.controller.progress.connect(self.on_progress); self.controller.result.connect(self.on_result); self.controller.error.connect(self.on_error); self.controller.cancelled.connect(lambda:self.state.message.emit("Processing cancelled.")); self.controller.busy_changed.connect(self.set_busy); self.state.changed.connect(self.refresh)
    def start(self,action,task): self.pending_action=action; self.controller.start(task)
    def set_busy(self,busy):
        for b in self.action_buttons:b.setEnabled(not busy)
        self.progress.setVisible(busy); self.cancel_btn.setVisible(busy)
        if not busy:self.progress.setValue(0)
    def on_progress(self,value,message):self.progress.setValue(value);self.state.message.emit(message)
    def on_error(self,message):QMessageBox.warning(self,"Unable to process image",message);self.state.message.emit("Operation failed. Please check the input and try again.")
    def load_image(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose image","","Images (*.jpg *.jpeg *.png *.bmp *.tif *.tiff)")
        if path:self.pending_path=path;self.start("load",load_image_task(path,2048))
    def apply_blur(self):
        d=self.state.data
        if d.original is None:return self.on_error("Choose an image first.")
        if not d.controlled:return self.on_error("Use Controlled Experiment mode to create Gaussian blur.")
        d.kernel_size=int(self.kernel.currentText());d.sigma=self.sigma.value();d.noise=0;self.start("blur",blur_task(d.original,d.kernel_size,d.sigma))
    def apply_noise(self):
        d=self.state.data
        if d.degraded is None:return self.on_error("Create or load a degraded image first.")
        d.noise=self.noise.value();self.start("noise",noise_task(d.degraded,d.noise))
    def run_restore(self,method):
        d=self.state.data
        if d.degraded is None:return self.on_error("Create or load a degraded image first.")
        kernel=int(self.kernel.currentText());sigma=self.sigma.value()
        if d.controlled:
            # The synthetic observation must always be restored with the same
            # transfer function that generated it. Parameter edits require a new blur.
            if d.otf is not None and (kernel != d.kernel_size or abs(sigma-d.sigma)>1e-9):
                QMessageBox.information(self,"PSF differs from synthetic blur","The current degraded image was generated with kernel %d and sigma %.3g. Restore will use that exact PSF. Apply Gaussian Blur again to generate a new observation with the selected parameters." % (d.kernel_size,d.sigma))
            kernel=d.kernel_size; sigma=d.sigma
        else:
            # Never reuse an OTF from an earlier image or synthetic experiment.
            d.otf=None; d.kernel_size=kernel; d.sigma=sigma
        p=self.threshold.value() if method=="inverse" else self.wiener_k.value();self.start(method,restore_task(method,d.degraded,d.original,d.controlled,kernel,sigma,p,d.otf,d.noise))
    def on_result(self,result):
        d=self.state.data;a=self.pending_action
        if a=="load":
            d.path=self.pending_path;d.original=result["image"];d.controlled=self.mode.currentIndex()==0;d.degraded=None if d.controlled else d.original.copy();d.otf=None;d.kernel_size=int(self.kernel.currentText());d.sigma=self.sigma.value();d.noise=0
            if result["original_shape"][:2]!=d.original.shape[:2]:QMessageBox.information(self,"Large image detected",f"A {result['original_shape'][1]} × {result['original_shape'][0]} image was loaded as a {d.original.shape[1]} × {d.original.shape[0]} working copy. The source file was not modified.")
        elif a=="blur":d.degraded=result["degraded"];d.otf=result["otf"]
        elif a=="noise":d.degraded=result
        else:setattr(d,a,result["image"]);setattr(d,f"{a}_response",result["response"]);setattr(d,f"{a}_time",result["time"]);setattr(d,f"{a}_metrics",result["metrics"]);d.otf=result["otf"]
        if a in ("load","blur","noise"):d.inverse=d.wiener=None;d.inverse_metrics=d.wiener_metrics=None;d.inverse_response=d.wiener_response=None
        self.state.notify({"load":"Image loaded successfully","blur":"Gaussian blur applied","noise":"Gaussian noise applied","inverse":"Inverse filtering completed","wiener":"Wiener filtering completed"}[a])
    def mode_changed(self):
        if self.controller.busy:return
        d=self.state.data;d.controlled=self.mode.currentIndex()==0;d.otf=None;d.kernel_size=int(self.kernel.currentText());d.sigma=self.sigma.value();d.noise=0
        if d.original is not None:d.degraded=None if d.controlled else d.original.copy();d.inverse=d.wiener=None;d.inverse_metrics=d.wiener_metrics=None;d.inverse_response=d.wiener_response=None
        self.model_note.setText("Synthetic mode creates a known Gaussian degradation using the selected PSF. Real-image mode treats the loaded file as the already-blurred observation and applies no additional blur. Its sharp original is unknown; results depend on how closely this assumed Gaussian PSF matches the actual blur.")
        self.state.notify("Restoration mode changed; degradation model reset")
    def clear_all(self):
        from .state import ProjectData
        self.state.data=ProjectData();self.state.notify("Project cleared")
    def refresh(self):
        d=self.state.data
        if d.controlled:
            self.original_panel.layout.itemAt(0).widget().setText("ORIGINAL SHARP REFERENCE")
            self.degraded_panel.layout.itemAt(0).widget().setText("SYNTHETICALLY DEGRADED")
            self.original_panel.set_image(d.original);self.degraded_panel.set_image(d.degraded)
        else:
            self.original_panel.layout.itemAt(0).widget().setText("SHARP REFERENCE UNAVAILABLE")
            self.original_panel.set_image(None)
            self.original_panel.label.setText("No sharp reference is available in real-image mode")
            self.degraded_panel.layout.itemAt(0).widget().setText("LOADED BLURRED OBSERVATION")
            self.degraded_panel.set_image(d.degraded)
        self.inverse_panel.set_image(d.inverse);self.wiener_panel.set_image(d.wiener)
        if d.original is None:self.details.setText("No image selected");return
        h,w=d.original.shape[:2];channels=1 if d.original.ndim==2 else d.original.shape[2];size=os.path.getsize(d.path)/1024 if d.path and os.path.exists(d.path) else 0;self.details.setText(f"{Path(d.path).name if d.path else 'Image'}  •  {w} × {h}  •  {channels} channel(s)  •  {size:.1f} KB  •  Ground truth {'available' if d.controlled else 'unavailable'}")
