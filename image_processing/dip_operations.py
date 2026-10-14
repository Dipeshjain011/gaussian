"""Traditional DIP operations used by the extensible toolkit pages."""
from __future__ import annotations

import cv2
import numpy as np


def apply_operation(name: str, image: np.ndarray, p: dict) -> np.ndarray:
    if image is None or np.asarray(image).size == 0:
        raise ValueError("Load a valid image first.")
    a = np.asarray(image)
    if a.dtype != np.uint8:
        a = np.clip(a, 0, 255).astype(np.uint8)
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY) if a.ndim == 3 and a.shape[2] >= 3 else a
    if name == "Image Cropping and ROI":
        x, y = int(p.get("x", 0)), int(p.get("y", 0))
        width, height = int(p.get("width", 0)), int(p.get("height", 0))
        if x < 0 or y < 0:
            raise ValueError("Crop X and Y coordinates must be non-negative.")
        if width <= 0 or height <= 0:
            raise ValueError("Crop width and height must be greater than zero.")
        image_height, image_width = a.shape[:2]
        if x + width > image_width or y + height > image_height:
            raise ValueError(
                f"ROI ({x}, {y}, {width}, {height}) exceeds image bounds "
                f"({image_width} × {image_height})."
            )
        cropped = a[y:y + height, x:x + width].copy()
        if cropped.size == 0:
            raise ValueError("The selected ROI is empty. Adjust its coordinates and size.")
        return cropped
    k = max(1, int(p.get("kernel", 3))) | 1
    sigma = max(.01, float(p.get("sigma", 1.0)))
    if name == "Image Negative": return 255 - a
    if name == "Image Resizing": return cv2.resize(a, (max(1, int(p.get("width", a.shape[1]))), max(1, int(p.get("height", a.shape[0])))), interpolation=cv2.INTER_AREA)
    if name in ("Image Rotation", "Image Rotation and Flip"):
        return cv2.rotate(a, {"90° clockwise": cv2.ROTATE_90_CLOCKWISE, "180°": cv2.ROTATE_180, "90° counterclockwise": cv2.ROTATE_90_COUNTERCLOCKWISE}.get(p.get("rotation"), cv2.ROTATE_90_CLOCKWISE))
    if name == "Image Flip": return cv2.flip(a, {"Horizontal": 1, "Vertical": 0, "Both": -1}.get(p.get("flip", "Horizontal"), 1))
    if name == "Brightness Adjustment": return cv2.convertScaleAbs(a, alpha=1.0, beta=int(p.get("brightness", 20)))
    if name == "Contrast Adjustment": return cv2.convertScaleAbs(a, alpha=float(p.get("contrast", 1.2)), beta=0)
    if name == "Gamma Correction":
        gamma=max(.05,float(p.get("gamma",1.0))); return np.clip(((a.astype(np.float32)/255.)**gamma)*255,0,255).astype(np.uint8)
    if name == "Contrast Stretching":
        lo,hi=float(gray.min()),float(gray.max()); return np.zeros_like(gray) if hi<=lo else np.clip((gray.astype(float)-lo)*255/(hi-lo),0,255).astype(np.uint8)
    if name in ("Mean Filtering", "Low-Pass Spatial Filtering"): return cv2.blur(a,(k,k))
    if name in ("Gaussian Filtering", "Gaussian Denoising"): return cv2.GaussianBlur(a,(k,k),sigma)
    if name in ("Median Filtering", "Median-Based Denoising"): return cv2.medianBlur(a,k)
    if name in ("Bilateral Filtering", "Bilateral Denoising"): return cv2.bilateralFilter(a, max(3,k), 75, 75)
    if name in ("Laplacian Edge Detection", "Laplacian Filtering"):
        return cv2.convertScaleAbs(cv2.Laplacian(gray,cv2.CV_32F,ksize= k if k in (1,3,5,7) else 3))
    if name == "Sobel Edge Detection":
        x=cv2.Sobel(gray,cv2.CV_32F,1,0,ksize=k if k in (1,3,5,7) else 3); y=cv2.Sobel(gray,cv2.CV_32F,0,1,ksize=k if k in (1,3,5,7) else 3); return cv2.convertScaleAbs(cv2.magnitude(x,y))
    if name == "Canny Edge Detection": return cv2.Canny(gray,int(p.get("threshold",80)),min(255,int(p.get("threshold",80))+80))
    if name == "Global Thresholding": return cv2.threshold(gray,int(p.get("threshold",127)),255,cv2.THRESH_BINARY)[1]
    if name == "Otsu Thresholding": return cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
    if name in ("Histogram Equalization", "Grayscale Histogram Equalization"): return cv2.equalizeHist(gray)
    if name == "Adaptive Histogram Equalization (CLAHE)": return cv2.createCLAHE(clipLimit=2.0,tileGridSize=(8,8)).apply(gray)
    if name in ("Erosion", "Dilation", "Opening", "Closing", "Morphological Gradient", "Top-Hat Transformation", "Black-Hat Transformation"):
        shape={"Rectangle":cv2.MORPH_RECT,"Ellipse":cv2.MORPH_ELLIPSE,"Cross":cv2.MORPH_CROSS}.get(p.get("shape","Rectangle"),cv2.MORPH_RECT); ker=cv2.getStructuringElement(shape,(k,k)); op={"Erosion":cv2.MORPH_ERODE,"Dilation":cv2.MORPH_DILATE,"Opening":cv2.MORPH_OPEN,"Closing":cv2.MORPH_CLOSE,"Morphological Gradient":cv2.MORPH_GRADIENT,"Top-Hat Transformation":cv2.MORPH_TOPHAT,"Black-Hat Transformation":cv2.MORPH_BLACKHAT}[name]; return cv2.morphologyEx(gray,op,ker,iterations=int(p.get("iterations",1)))
    if name == "RGB Channel Separation": return np.concatenate([a[:,:,0],a[:,:,1],a[:,:,2]],axis=1) if a.ndim==3 else gray
    if name == "RGB-to-Grayscale Conversion": return gray
    if name == "RGB-to-HSV Conversion": return cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2HSV) if a.ndim==3 else gray
    if name == "Magnitude Spectrum Visualization": return np.uint8(np.clip(255*(np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(gray))))/np.log1p(np.abs(np.fft.fft2(gray))).max()),0,255))
    if name == "Gaussian Noise Generation":
        rng=np.random.default_rng(int(p.get("seed",0))); return np.clip(a.astype(float)+rng.normal(0,float(p.get("noise",15)),a.shape),0,255).astype(np.uint8)
    if name == "Image Transpose": return cv2.transpose(a)
    raise NotImplementedError(f"{name} is registered but its processing handler is not implemented yet.")
