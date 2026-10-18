from __future__ import annotations

import time
import numpy as np

from evaluation.metrics import image_metrics
from image_processing.frequency_domain import log_magnitude_spectrum
from image_processing.gaussian_degradation import gaussian_otf
from image_processing.inverse_filter import inverse_restore
from image_processing.preprocessing import add_gaussian_noise, gaussian_blur
from image_processing.wiener_filter import wiener_restore


def blur_task(image, kernel, sigma):
    def task(context):
        context.report(15, "Applying Gaussian blur...")
        degraded = gaussian_blur(image, kernel, sigma)
        context.report(65, "Creating degradation model H(u,v)...")
        otf = gaussian_otf(image.shape[:2], kernel, sigma)
        context.report(100, "Gaussian blur completed")
        return {"degraded": degraded, "otf": otf}
    return task


def noise_task(image, level):
    def task(context):
        context.report(20, "Generating Gaussian noise...")
        result = add_gaussian_noise(image, level)
        context.report(100, "Noise applied")
        return result
    return task


def restore_task(method, degraded, reference, controlled, kernel, sigma, parameter, otf=None, noise_level=0.0):
    # Snapshot the sharp reference before the worker runs. In controlled mode this
    # must be the original image, never the blurred/degraded image.
    ground_truth_reference = None if reference is None else np.asarray(reference).copy()
    degraded_input = np.asarray(degraded).copy()
    if method not in ("inverse", "wiener"):
        raise ValueError("Restoration method must be 'inverse' or 'wiener'.")
    if kernel < 3 or kernel % 2 == 0 or not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("The assumed Gaussian PSF requires an odd kernel of at least 3 and a finite sigma greater than zero.")

    if controlled and ground_truth_reference is None:
        raise ValueError("Ground-truth metrics require the original sharp reference image.")
    if controlled and ground_truth_reference.shape != degraded_input.shape:
        raise ValueError("The sharp reference and degraded image must have matching dimensions.")

    def task(context):
        context.report(10, "Preparing the matching degradation model H(u,v)...")
        if controlled:
            # Synthetic blur and restoration share the exact same discrete PSF,
            # OTF dimensions, and unshifted FFT convention.
            processing_input = degraded_input
            transfer_function = otf if otf is not None else gaussian_otf(processing_input.shape[:2], kernel, sigma)
            crop = (0, 0, processing_input.shape[1], processing_input.shape[0])
        else:
            # A real observation is already degraded. Extend its borders before
            # circular FFT filtering to reduce wraparound seams, then crop back.
            pad = max(8, 2 * (kernel // 2))
            padding_mode = "reflect" if min(degraded_input.shape[:2]) > 1 else "edge"
            if degraded_input.ndim == 2:
                processing_input = np.pad(degraded_input, ((pad, pad), (pad, pad)), mode=padding_mode)
            else:
                processing_input = np.pad(degraded_input, ((pad, pad), (pad, pad), (0, 0)), mode=padding_mode)
            transfer_function = gaussian_otf(processing_input.shape[:2], kernel, sigma)
            crop = (pad, pad, degraded_input.shape[1], degraded_input.shape[0])
        context.report(30, f"Applying {method} filter...")
        start = time.perf_counter()
        if method == "inverse":
            restored_padded, response, spectrum = inverse_restore(processing_input, transfer_function, parameter)
        else:
            noise_variance = None
            if noise_level and noise_level > 0:
                scale = 255.0 if np.max(processing_input) > 1 else 1.0
                noise_variance = (noise_level * scale) ** 2
            restored_padded, response, spectrum = wiener_restore(processing_input, transfer_function, parameter, noise_variance)
        top, left, width, height = crop
        restored = restored_padded[top:top + height, left:left + width]
        if method == "inverse":
            cutoff = float(parameter) * float(np.max(np.abs(transfer_function)))
            denominator = np.abs(transfer_function) ** 2 + cutoff ** 2
        else:
            scale = 255.0 if np.max(degraded_input) > 1 else 1.0
            k_effective = float(parameter)
            if noise_level and noise_level > 0:
                estimated_noise_variance = (noise_level * scale) ** 2
                k_effective = max(k_effective, estimated_noise_variance / max(float(np.mean(np.asarray(degraded_input, dtype=np.float64) ** 2)), np.finfo(float).eps))
            denominator = np.abs(transfer_function) ** 2 + k_effective
        logger = __import__("logging").getLogger(__name__)
        logger.info("%s restoration diagnostics: degraded[min,max]=(%g,%g), |H|[min,max]=(%g,%g), denominator[min,max]=(%g,%g), output[min,max]=(%g,%g), shape=%s",
                    method, float(np.min(degraded_input)), float(np.max(degraded_input)), float(np.min(np.abs(transfer_function))), float(np.max(np.abs(transfer_function))),
                    float(np.min(denominator)), float(np.max(denominator)), float(np.min(restored)), float(np.max(restored)), restored.shape)
        if restored.shape != degraded_input.shape or not np.all(np.isfinite(restored)):
            raise FloatingPointError("Restoration output failed shape or finite-value checks.")
        elapsed = time.perf_counter() - start
        context.report(75, "Calculating quality metrics...")
        # Metrics are always computed against the preserved original sharp image in
        # controlled experiments. Real-blurred mode has no ground truth and must
        # never report reference-based MSE/PSNR/SSIM.
        metrics = image_metrics(ground_truth_reference, restored) if controlled else None
        context.report(100, "Restoration completed")
        return {"method": method, "image": restored, "response": response,
                "spectrum": spectrum, "otf": transfer_function, "time": elapsed, "metrics": metrics}
    return task


from image_processing.frequency_domain import (
    apply_frequency_filter,
    array_to_colormap_rgb,
    calculate_spectral_metrics,
    compute_spectrum,
    generate_filter_transfer_function,
    log_magnitude_spectrum,
)


def frequency_task(
    original,
    degraded=None,
    otf=None,
    kernel=15,
    sigma=3.0,
    response=None,
    response_source="auto",
    transform_type="DFT (Fourier)",
    spectrum_mode="Log Magnitude",
    filter_type="Gaussian Low Pass",
    d0=30.0,
    cmap="magma",
):
    """Build a worker for frequency analysis without shadowing closure inputs."""
    original_input = original
    degraded_input = degraded

    def task(context):
        original_array = np.asarray(original_input)
        if original_array.ndim not in (2, 3):
            raise ValueError("Frequency analysis expects grayscale or color images.")
        if not np.all(np.isfinite(original_array)):
            raise ValueError("The input image contains invalid numerical values.")

        context.report(10, "Generating filter transfer function H(u,v)...")
        shape = original_array.shape[:2]
        h_filter = generate_filter_transfer_function(shape, filter_type=filter_type, d0=d0)

        # Handle degraded input or synthesize from filter
        if degraded_input is None:
            context.report(25, "Synthesizing frequency degradation...")
            degraded_array = apply_frequency_filter(original_array, h_filter)
        else:
            degraded_array = np.asarray(degraded_input)

        if degraded_array.ndim not in (2, 3):
            raise ValueError("Degraded image must be grayscale or color.")
        if degraded_array.shape[:2] != original_array.shape[:2]:
            raise ValueError("Original and degraded images must have matching dimensions.")

        context.report(40, f"Computing reference {transform_type} spectrum...")
        orig_spec = compute_spectrum(original_array, transform_type=transform_type, mode=spectrum_mode)

        context.report(60, f"Computing degraded {transform_type} spectrum...")
        deg_spec = compute_spectrum(degraded_array, transform_type=transform_type, mode=spectrum_mode)

        context.report(75, "Generating restoration filter response...")
        actual_source = response_source
        if response is None:
            # Derive Wiener restoration response from H(u,v): W = H* / (|H|^2 + K)
            k_const = 0.02
            h_sq = h_filter**2
            resp_filter = np.abs(h_filter / (h_sq + k_const))
            actual_source = "synthesized"
        else:
            try:
                resp_arr = np.asarray(response)
                if resp_arr.size > 0 and resp_arr.shape[:2] == shape and np.all(np.isfinite(resp_arr)):
                    # If response comes from unshifted OTF filtering, shift DC to center for visual consistency
                    resp_filter = np.fft.fftshift(np.abs(resp_arr))
                else:
                    k_const = 0.02
                    h_sq = h_filter**2
                    resp_filter = np.abs(h_filter / (h_sq + k_const))
                    actual_source = "synthesized"
            except Exception:
                k_const = 0.02
                h_sq = h_filter**2
                resp_filter = np.abs(h_filter / (h_sq + k_const))
                actual_source = "synthesized"

        context.report(85, "Rendering scientific colormaps...")
        # Colormap visual representations
        orig_spec_rgb = array_to_colormap_rgb(orig_spec, cmap_name=cmap)
        deg_spec_rgb = array_to_colormap_rgb(deg_spec, cmap_name=cmap)
        h_rgb = array_to_colormap_rgb(h_filter, cmap_name=cmap)
        resp_rgb = array_to_colormap_rgb(np.log1p(np.abs(resp_filter)), cmap_name=cmap)

        # Quantitative spectral roll-off metrics
        spectral_metrics = calculate_spectral_metrics(orig_spec, deg_spec, d0=d0)

        # Backward-compatible OTF computation
        if otf is None:
            otf_value = gaussian_otf(shape, kernel, sigma)
        else:
            otf_value = otf

        context.report(100, "Frequency analysis completed")
        return {
            "original": original_array.copy(),
            "degraded": degraded_array.copy(),
            "original_spectrum": orig_spec,
            "degraded_spectrum": deg_spec,
            "original_spectrum_rgb": orig_spec_rgb,
            "degraded_spectrum_rgb": deg_spec_rgb,
            "h_filter": h_filter,
            "h_transfer_rgb": h_rgb,
            "h_display": np.fft.fftshift(np.abs(otf_value)),
            "otf": otf_value,
            "response": resp_filter,
            "response_rgb": resp_rgb,
            "response_source": actual_source,
            "metrics": spectral_metrics,
            "transform_type": transform_type,
            "spectrum_mode": spectrum_mode,
            "filter_type": filter_type,
            "d0": float(d0),
        }

    return task

