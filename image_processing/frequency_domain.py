from __future__ import annotations

import matplotlib
import numpy as np
import scipy.fftpack


def channels(image: np.ndarray):
    return [image] if image.ndim == 2 else [image[..., i] for i in range(image.shape[2])]


def fft_channels(image: np.ndarray) -> list[np.ndarray]:
    return [np.fft.fft2(channel.astype(np.float64)) for channel in channels(image)]


def log_magnitude_spectrum(image: np.ndarray) -> np.ndarray:
    gray = image if image.ndim == 2 else np.mean(image[..., :3], axis=2)
    shifted = np.fft.fftshift(np.fft.fft2(gray.astype(np.float64)))
    return np.log1p(np.abs(shifted))


def reconstruct(transforms: list[np.ndarray], reference: np.ndarray) -> np.ndarray:
    """Reconstruct channel arrays without display-range clipping or quantization."""
    restored = [np.real(np.fft.ifft2(item)) for item in transforms]
    return restored[0] if reference.ndim == 2 else np.stack(restored, axis=2)


def compute_spectrum(
    image: np.ndarray,
    transform_type: str = "DFT (Fourier)",
    mode: str = "Log Magnitude",
) -> np.ndarray:
    """Compute the 2D centered transform spectrum according to mode.

    Parameters
    ----------
    image : np.ndarray
        Input 2D grayscale or 3D color image array.
    transform_type : str
        'DFT (Fourier)', 'FFT', or 'DCT (Cosine)'.
    mode : str
        'Log Magnitude', 'Magnitude', 'Phase Spectrum', or 'Power Spectrum'.

    Returns
    -------
    np.ndarray
        2D float array representing the centered spectrum.
    """
    gray = image if image.ndim == 2 else np.mean(image[..., :3], axis=2)
    gray = gray.astype(np.float64)

    tt = transform_type.lower()
    m = mode.lower()

    if "dct" in tt:
        # 2D Discrete Cosine Transform (ortho normalized)
        dct_coeffs = scipy.fftpack.dctn(gray, norm="ortho")
        if "phase" in m:
            return np.zeros_like(dct_coeffs)
        if "power" in m:
            return np.log1p(dct_coeffs**2)
        if "log" in m:
            return np.log1p(np.abs(dct_coeffs))
        return np.abs(dct_coeffs)

    # Standard 2D DFT with centered zero-frequency DC component
    shifted = np.fft.fftshift(np.fft.fft2(gray))
    if "phase" in m:
        return np.angle(shifted)
    if "power" in m:
        return np.log1p(np.abs(shifted) ** 2)
    if "log" in m:
        return np.log1p(np.abs(shifted))
    return np.abs(shifted)


def generate_filter_transfer_function(
    shape: tuple[int, int],
    filter_type: str = "Gaussian Low Pass",
    d0: float = 30.0,
    order: int = 2,
) -> np.ndarray:
    """Generate a centered 2D filter transfer function H(u,v) on grid shape.

    The transfer function has its DC (u=0, v=0) component at the center (M/2, N/2).
    """
    rows, cols = shape[:2]
    u = np.arange(rows) - rows / 2.0
    v = np.arange(cols) - cols / 2.0
    u_grid, v_grid = np.meshgrid(u, v, indexing="ij")
    dist = np.sqrt(u_grid**2 + v_grid**2)
    cutoff = max(0.5, float(d0))
    n = max(1, int(order))

    ft = filter_type.lower().replace("-", " ").strip()

    if "gaussian" in ft and "high" in ft:
        return 1.0 - np.exp(-(dist**2) / (2.0 * (cutoff**2)))
    if "butterworth" in ft and "high" in ft:
        d_safe = np.where(dist == 0, 1e-8, dist)
        h = 1.0 / (1.0 + (cutoff / d_safe) ** (2 * n))
        h[dist == 0] = 0.0
        return h
    if "butterworth" in ft:
        return 1.0 / (1.0 + (dist / cutoff) ** (2 * n))
    if "ideal" in ft and "high" in ft:
        return np.where(dist > cutoff, 1.0, 0.0)
    if "ideal" in ft:
        return np.where(dist <= cutoff, 1.0, 0.0)
    if "none" in ft or "all" in ft:
        return np.ones((rows, cols), dtype=np.float64)

    # Default: Gaussian Low Pass
    return np.exp(-(dist**2) / (2.0 * (cutoff**2)))


def apply_frequency_filter(image: np.ndarray, h_centered: np.ndarray) -> np.ndarray:
    """Filter an image in the frequency domain with a centered transfer function."""
    h_uncentered = np.fft.ifftshift(h_centered)
    arr = np.asarray(image, dtype=np.float64)

    if arr.ndim == 2:
        f = np.fft.fft2(arr)
        filtered = np.real(np.fft.ifft2(f * h_uncentered))
        return np.clip(filtered, 0, 255).astype(np.uint8)

    channels_out = []
    for c in range(arr.shape[2]):
        f = np.fft.fft2(arr[..., c])
        filtered = np.real(np.fft.ifft2(f * h_uncentered))
        channels_out.append(filtered)
    out = np.stack(channels_out, axis=2)
    return np.clip(out, 0, 255).astype(np.uint8)


def array_to_colormap_rgb(data: np.ndarray, cmap_name: str = "magma") -> np.ndarray:
    """Convert a 2D float array into a uint8 RGB image using a Matplotlib colormap."""
    arr = np.asarray(data, dtype=np.float64)
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    vmin = float(arr.min())
    vmax = float(arr.max())
    if vmax > vmin:
        norm = (arr - vmin) / (vmax - vmin)
    else:
        norm = np.zeros_like(arr)

    try:
        cmap = matplotlib.colormaps[cmap_name]
    except Exception:
        cmap = matplotlib.colormaps["magma"]

    rgba = cmap(norm)
    return (rgba[..., :3] * 255.0).astype(np.uint8)


def calculate_spectral_metrics(
    ref_spectrum: np.ndarray,
    deg_spectrum: np.ndarray,
    d0: float = 30.0,
) -> dict[str, float]:
    """Compute spectral energy metrics comparing reference and degraded spectra."""
    rows, cols = ref_spectrum.shape[:2]
    u = np.arange(rows) - rows / 2.0
    v = np.arange(cols) - cols / 2.0
    u_grid, v_grid = np.meshgrid(u, v, indexing="ij")
    dist = np.sqrt(u_grid**2 + v_grid**2)

    cutoff = max(1.0, float(d0))
    hf_mask = dist > cutoff

    ref_energy = np.sum(ref_spectrum**2)
    deg_energy = np.sum(deg_spectrum**2)

    ref_hf_energy = np.sum((ref_spectrum[hf_mask]) ** 2)
    deg_hf_energy = np.sum((deg_spectrum[hf_mask]) ** 2)

    hf_attenuation = 0.0
    if ref_hf_energy > 1e-9:
        hf_attenuation = max(0.0, (1.0 - (deg_hf_energy / ref_hf_energy)) * 100.0)

    hf_ratio_deg = (deg_hf_energy / deg_energy * 100.0) if deg_energy > 1e-9 else 0.0
    hf_ratio_ref = (ref_hf_energy / ref_energy * 100.0) if ref_energy > 1e-9 else 0.0

    return {
        "cutoff_d0": float(d0),
        "hf_attenuation_pct": float(hf_attenuation),
        "hf_ratio_ref": float(hf_ratio_ref),
        "hf_ratio_deg": float(hf_ratio_deg),
    }


