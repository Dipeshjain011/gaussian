from __future__ import annotations
import time
import cv2
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea, QSpinBox, QDoubleSpinBox, QComboBox, QVBoxLayout, QWidget
from utils.image_utils import save_image
from app.widgets import ImagePanel, Card
from image_processing.preprocessing import read_image
from image_processing.dip_operations import apply_operation


class DipPage(QWidget):
    def __init__(self, feature):
        super().__init__(); self.feature=feature; self.source=None; self.output=None
        outer=QVBoxLayout(self); outer.setContentsMargins(26,20,26,20)
        title=QLabel(feature.title); title.setObjectName("pageTitle"); outer.addWidget(title)
        desc=QLabel(feature.description); desc.setWordWrap(True); desc.setObjectName("muted"); outer.addWidget(desc)
        self.scroller=QScrollArea(); self.scroller.setWidgetResizable(True); self.scroller.setFrameShape(QScrollArea.NoFrame); outer.addWidget(self.scroller,1)
        body=QWidget(); self.scroller.setWidget(body); layout=QVBoxLayout(body); layout.setContentsMargins(0,8,0,0); layout.setSpacing(14)
        ctl=Card("Input and parameters"); layout.addWidget(ctl)
        bar=QHBoxLayout(); self.load=QPushButton("Load Image"); self.info=QLabel("No image loaded"); self.info.setWordWrap(True); bar.addWidget(self.load); bar.addWidget(self.info,1); ctl.layout.addLayout(bar)
        self.controls={}; self.add_control(ctl.layout)
        buttons=QHBoxLayout(); self.apply=QPushButton("Apply Operation"); self.apply.setObjectName("primaryButton"); self.reset=QPushButton("Reset Parameters"); self.save=QPushButton("Save Result"); self.save.setEnabled(False); buttons.addWidget(self.apply); buttons.addWidget(self.reset); buttons.addWidget(self.save); ctl.layout.addLayout(buttons)
        previews=QHBoxLayout(); self.input_panel=ImagePanel("Input"); self.output_panel=ImagePanel("Output"); previews.addWidget(self.input_panel,1); previews.addWidget(self.output_panel,1); layout.addLayout(previews)
        self.status=QLabel("Load an image to begin."); self.status.setWordWrap(True); self.status.setObjectName("muted"); layout.addWidget(self.status); layout.addStretch()
        self.load.clicked.connect(self.load_image); self.apply.clicked.connect(self.run); self.reset.clicked.connect(self.reset_parameters); self.save.clicked.connect(self.save_result)

    def add_control(self, layout):
        name=self.feature.title
        def spin(key,label,minimum,maximum,value,step=1):
            layout.addWidget(QLabel(label)); w=QSpinBox(); w.setRange(minimum,maximum); w.setValue(value); w.setSingleStep(step); self.controls[key]=w; layout.addWidget(w)
        def combo(key,label,values):
            layout.addWidget(QLabel(label)); w=QComboBox(); w.addItems(values); self.controls[key]=w; layout.addWidget(w)
        def double(key,label,minimum,maximum,value,step):
            layout.addWidget(QLabel(label)); w=QDoubleSpinBox(); w.setRange(minimum,maximum); w.setValue(value); w.setSingleStep(step); self.controls[key]=w; layout.addWidget(w)
        if name in ("Image Resizing",): spin("width","Width (px)",1,20000,512); spin("height","Height (px)",1,20000,512)
        if name == "Image Cropping and ROI":
            spin("x", "X coordinate", 0, 20000, 0)
            spin("y", "Y coordinate", 0, 20000, 0)
            spin("width", "Crop width (px)", 1, 20000, 256)
            spin("height", "Crop height (px)", 1, 20000, 256)
        if name in ("Mean Filtering","Low-Pass Spatial Filtering","Gaussian Filtering","Gaussian Denoising","Median Filtering","Median-Based Denoising","Bilateral Filtering","Bilateral Denoising","Laplacian Filtering","Laplacian Edge Detection","Sobel Edge Detection","Erosion","Dilation","Opening","Closing","Morphological Gradient","Top-Hat Transformation","Black-Hat Transformation"):
            spin("kernel","Odd kernel size",1,99,3,2)
        if "Gaussian" in name and name not in ("Gaussian Noise Generation",): double("sigma","Sigma",.01,100,1,.1)
        if name in ("Brightness Adjustment",): spin("brightness","Brightness offset",-255,255,20)
        if name=="Contrast Adjustment": double("contrast","Contrast scale",.1,5,1.2,.1)
        if name=="Gamma Correction": double("gamma","Gamma",.05,10,1,.05)
        if name in ("Global Thresholding","Canny Edge Detection"): spin("threshold","Threshold",0,255,127)
        if name.startswith("Morphological") or name in ("Erosion","Dilation","Opening","Closing","Top-Hat Transformation","Black-Hat Transformation"):
            combo("shape","Kernel shape",["Rectangle","Ellipse","Cross"]); spin("iterations","Iterations",1,20,1)
        if name=="Image Flip": combo("flip","Flip direction",["Horizontal","Vertical","Both"])
        if name=="Image Rotation": combo("rotation","Rotation",["90° clockwise","180°","90° counterclockwise"])
        if name=="Gaussian Noise Generation": spin("noise","Noise standard deviation",0,100,15); spin("seed","Random seed",0,2147483647,0)

    def load_image(self):
        path,_=QFileDialog.getOpenFileName(self,"Load image","","Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if not path:return
        try:
            # read_image already normalizes OpenCV's BGR/BGRA data to RGB/RGBA.
            image=read_image(path)
            self.source=image; self.output=None; self.save.setEnabled(False); self.input_panel.set_image(image); self.output_panel.set_image(None); self.info.setText(f"{path.split('/')[-1]} · {image.shape[1]} × {image.shape[0]} · {'color' if image.ndim==3 else 'grayscale'}")
            if self.feature.title == "Image Cropping and ROI":
                self.controls["x"].setMaximum(image.shape[1] - 1)
                self.controls["y"].setMaximum(image.shape[0] - 1)
                self.controls["width"].setRange(1, image.shape[1])
                self.controls["height"].setRange(1, image.shape[0])
                self.controls["width"].setValue(image.shape[1])
                self.controls["height"].setValue(image.shape[0])
        except Exception as exc: QMessageBox.warning(self,"Image could not be loaded",str(exc))

    def params(self):
        out={}
        for k,w in self.controls.items(): out[k]=w.currentText() if isinstance(w,QComboBox) else w.value()
        return out
    def run(self):
        if self.source is None: QMessageBox.information(self,"Image required","Load an image first."); return
        start=time.perf_counter()
        try:
            self.output=apply_operation(self.feature.title,self.source,self.params()); self.output_panel.set_image(self.output); self.save.setEnabled(True)
            dimensions=f"Original: {self.source.shape[1]} × {self.source.shape[0]} · Result: {self.output.shape[1]} × {self.output.shape[0]}" if self.feature.title == "Image Cropping and ROI" else f"{self.output.shape[1]} × {self.output.shape[0]}"
            self.status.setText(f"Completed in {(time.perf_counter()-start)*1000:.1f} ms · {dimensions}")
        except Exception as exc: QMessageBox.warning(self,"Operation unavailable or invalid",str(exc))
    def reset_parameters(self):
        for w in self.controls.values():
            if isinstance(w,QComboBox): w.setCurrentIndex(0)
            elif isinstance(w,QSpinBox):
                key=next((k for k,v in self.controls.items() if v is w),None)
                defaults={"x":0,"y":0,"width":256,"height":256,"kernel":3,"brightness":20,"threshold":127,"iterations":1,"noise":15,"seed":0}
                if key in defaults: w.setValue(min(w.maximum(),max(w.minimum(),defaults[key])))
            elif isinstance(w,QDoubleSpinBox):
                key=next((k for k,v in self.controls.items() if v is w),None)
                defaults={"sigma":1.0,"contrast":1.2,"gamma":1.0}
                if key in defaults: w.setValue(defaults[key])
        self.status.setText("Parameters reset to their defaults.")

    def save_result(self):
        if self.output is None: return
        path,_=QFileDialog.getSaveFileName(self,"Save processed image","cropped.png","PNG (*.png);;JPEG (*.jpg);;TIFF (*.tiff)")
        if path and not save_image(path,self.output):
            QMessageBox.warning(self,"Save failed","The result could not be saved to the selected path.")
