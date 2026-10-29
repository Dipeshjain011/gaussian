"""Worker task for running restoration comparison off the GUI thread."""
from __future__ import annotations

import logging
import time
import numpy as np

from evaluation.metrics import image_metrics
from image_processing.gaussian_degradation import gaussian_otf
from image_processing.inverse_filter import inverse_restore
from image_processing.preprocessing import add_gaussian_noise
from image_processing.wiener_filter import wiener_restore
from utils.thread_utils import CancelledError

logger = logging.getLogger(__name__)


def comparison_task(
    image: np.ndarray,
    kernel_size: int = 15,
    sigma: float = 3.0,
    noise_level: float = 0.0,
    controlled: bool = True,
    threshold: float = 0.08,
    wiener_k: float = 0.03,
):
    """Factory creating an asynchronous task for comprehensive restoration comparison.

    Parameters
    ----------
    image : np.ndarray
        Input image. In controlled mode, this is the clean ground truth.
        In uncontrolled mode, this is the degraded observation itself.
    kernel_size : int
        Gaussian blur kernel size (must be odd integer >= 3).
    sigma : float
        Gaussian standard deviation (sigma > 0).
    noise_level : float
        Synthetic Gaussian noise standard deviation fraction (0.0 to 1.0).
    controlled : bool
        True if running a controlled experiment with sharp ground truth available;
        False if running on an uncontrolled/real blurred observation.
    threshold : float
        Inverse filter relative H threshold (default 0.08).
    wiener_k : float
        Wiener filter constant noise-to-signal parameter (default 0.03).
    """
    input_image = np.asarray(image).copy()

    def task(context):
        t_total_start = time.perf_counter()

        # -------------------------------------------------------------
        # Stage 1: Validation
        # -------------------------------------------------------------
        context.report(5, "Validating input image and parameters...")
        context.check_cancelled()
        t0 = time.perf_counter()

        if input_image.ndim not in (2, 3):
            raise ValueError("Input image must be a 2D grayscale or 3D multichannel array.")
        if input_image.size == 0 or not np.all(np.isfinite(input_image)):
            raise ValueError("Input image contains empty or non-finite values.")
        if kernel_size < 3 or kernel_size % 2 == 0:
            raise ValueError(f"Kernel size must be an odd integer >= 3 (got {kernel_size}).")
        if not np.isfinite(sigma) or sigma <= 0:
            raise ValueError(f"Sigma must be a finite positive number (got {sigma}).")
        if not np.isfinite(noise_level) or noise_level < 0:
            raise ValueError(f"Noise level must be non-negative (got {noise_level}).")

        h, w = input_image.shape[:2]
        if h < kernel_size or w < kernel_size:
            raise ValueError(f"Image dimensions ({w}x{h}) must be at least kernel size ({kernel_size}).")

        t_validate = time.perf_counter() - t0

        # -------------------------------------------------------------
        # Stage 2: Degradation & OTF Generation
        # -------------------------------------------------------------
        context.report(20, "Generating degradation model and observation...")
        context.check_cancelled()
        t0 = time.perf_counter()

        # Compute optical transfer function once
        otf = gaussian_otf((h, w), kernel_size, sigma)

        if controlled:
            # Controlled synthetic degradation: apply circular convolution with matching OTF
            source = input_image.astype(np.float64)
            if source.ndim == 2:
                blurred = np.real(np.fft.ifft2(np.fft.fft2(source) * otf))
            else:
                blurred = np.stack(
                    [np.real(np.fft.ifft2(np.fft.fft2(source[..., i]) * otf)) for i in range(source.shape[2])],
                    axis=2,
                )
            if noise_level > 0:
                degraded = add_gaussian_noise(blurred, noise_level)
            else:
                degraded = blurred
        else:
            # Uncontrolled mode: input image is already the degraded observation
            degraded = input_image.astype(np.float64)

        t_degraded = time.perf_counter() - t0

        # -------------------------------------------------------------
        # Stage 3: Inverse Filtering
        # -------------------------------------------------------------
        context.report(45, "Executing inverse filter restoration...")
        context.check_cancelled()
        t0 = time.perf_counter()

        inv_img, inv_response, _ = inverse_restore(degraded, otf, threshold=threshold)
        if not np.all(np.isfinite(inv_img)):
            raise FloatingPointError("Inverse restoration produced non-finite values.")
        t_inverse = time.perf_counter() - t0

        # -------------------------------------------------------------
        # Stage 4: Wiener Filtering
        # -------------------------------------------------------------
        context.report(70, "Executing Wiener filter restoration...")
        context.check_cancelled()
        t0 = time.perf_counter()

        noise_variance = None
        if noise_level > 0:
            scale = 255.0 if np.max(degraded) > 1.0 else 1.0
            noise_variance = (noise_level * scale) ** 2

        wiener_img, wiener_response, _ = wiener_restore(
            degraded, otf, k=wiener_k, noise_variance=noise_variance
        )
        if not np.all(np.isfinite(wiener_img)):
            raise FloatingPointError("Wiener restoration produced non-finite values.")
        t_wiener = time.perf_counter() - t0

        # -------------------------------------------------------------
        # Stage 5: Quantitative Metrics Calculation
        # -------------------------------------------------------------
        context.report(85, "Calculating quantitative metrics...")
        context.check_cancelled()
        t0 = time.perf_counter()

        if controlled:
            # Metrics are strictly computed against genuine ground truth reference
            degraded_metrics = image_metrics(input_image, degraded)
            inv_metrics = image_metrics(input_image, inv_img)
            wiener_metrics = image_metrics(input_image, wiener_img)
        else:
            # Uncontrolled mode: ground truth is unavailable, so reference metrics are N/A
            degraded_metrics = None
            inv_metrics = None
            wiener_metrics = None

        t_metrics = time.perf_counter() - t0
        t_total = time.perf_counter() - t_total_start

        logger.info(
            "Restoration comparison completed: shape=%s, controlled=%s, k=%d, sigma=%.2f, noise=%.3f | "
            "Validate: %.4fs, Degrade: %.4fs, Inverse: %.4fs, Wiener: %.4fs, Metrics: %.4fs, Total: %.4fs",
            input_image.shape, controlled, kernel_size, sigma, noise_level,
            t_validate, t_degraded, t_inverse, t_wiener, t_metrics, t_total
        )

        context.report(100, "Comparison completed successfully")

        return {
            "degraded": degraded,
            "otf": otf,
            "inverse": inv_img,
            "wiener": wiener_img,
            "inverse_response": inv_response,
            "wiener_response": wiener_response,
            "inverse_time": t_inverse,
            "wiener_time": t_wiener,
            "degraded_time": t_degraded,
            "metric_time": t_metrics,
            "total_time": t_total,
            "degraded_metrics": degraded_metrics,
            "inverse_metrics": inv_metrics,
            "wiener_metrics": wiener_metrics,
            "kernel_size": kernel_size,
            "sigma": sigma,
            "noise": noise_level,
            "controlled": controlled,
        }

    return task
