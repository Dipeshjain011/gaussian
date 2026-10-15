"""Generate small, genuine DIP examples for the dashboard from its source asset."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from .gaussian_degradation import gaussian_otf
from .inverse_filter import inverse_restore
from .preprocessing import gaussian_blur, read_image
from .wiener_filter import wiener_restore


def _rgb_colormap(gray: np.ndarray, color_map: int) -> np.ndarray:
    return cv2.cvtColor(cv2.applyColorMap(gray, color_map), cv2.COLOR_BGR2RGB)


def _display_normalize(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=np.float64)
    low, high = float(np.min(values)), float(np.max(values))
    if high <= low:
        return np.zeros(values.shape, dtype=np.uint8)
    return np.clip((values - low) * 255.0 / (high - low), 0, 255).astype(np.uint8)


def _histogram_image(gray: np.ndarray) -> np.ndarray:
    canvas = np.full((180, 180, 3), 247, dtype=np.uint8)
    histogram = cv2.calcHist([gray], [0], None, [64], [0, 256]).ravel()
    histogram /= max(float(histogram.max()), 1.0)
    for index, value in enumerate(histogram):
        x0, x1 = int(index * 180 / len(histogram)), int((index + 1) * 180 / len(histogram))
        height = int(value * 150)
        canvas[165 - height:165, x0:max(x0 + 1, x1)] = (18, 100, 245)
    canvas[165:167] = (185, 205, 230)
    return canvas


def _glcm_image(gray: np.ndarray) -> np.ndarray:
    quantized = (gray[::4, ::4] // 16).astype(np.uint8)
    matrix = np.zeros((16, 16), dtype=np.float64)
    if quantized.shape[1] > 1:
        np.add.at(matrix, (quantized[:, :-1].ravel(), quantized[:, 1:].ravel()), 1)
    return _rgb_colormap(_display_normalize(matrix), cv2.COLORMAP_BONE)


def build_dashboard_examples(asset_path: str | Path) -> dict[str, np.ndarray]:
    """Return dashboard assets derived from a real project image and algorithms."""
    source = read_image(str(asset_path))
    source = cv2.resize(source, (256, 256), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(source, cv2.COLOR_RGB2GRAY)
    blurred = gaussian_blur(source, 15, 3.0)
    otf = gaussian_otf(source.shape[:2], 15, 3.0)
    inverse = inverse_restore(blurred, otf, 0.08)[0]
    wiener = wiener_restore(blurred, otf, 0.03)[0]
    spectrum = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(gray.astype(np.float64)))))
    dct = cv2.dct(gray.astype(np.float32) / 255.0)
    threshold = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    edges = cv2.Canny(gray, 60, 150)
    enhanced = cv2.equalizeHist(gray)
    return {
        "original": source,
        "blurred": blurred,
        "inverse": inverse,
        "wiener": wiener,
        "basic": source,
        "histogram": _histogram_image(gray),
        "enhancement": enhanced,
        "edges": edges,
        "frequency": _rgb_colormap(_display_normalize(spectrum), cv2.COLORMAP_JET),
        "color": source,
        "threshold": threshold,
        "transform": _rgb_colormap(_display_normalize(np.log1p(np.abs(dct))), cv2.COLORMAP_BONE),
        "texture": _glcm_image(gray),
    }
