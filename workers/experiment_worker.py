from __future__ import annotations

import time
import pandas as pd
import numpy as np

from evaluation.metrics import image_metrics
from image_processing.gaussian_degradation import gaussian_otf
from image_processing.inverse_filter import inverse_restore
from image_processing.preprocessing import add_gaussian_noise, gaussian_blur
from image_processing.wiener_filter import wiener_restore


def experiment_task(
    image,
    sigmas: list[float] | tuple[float, ...] | None = None,
    noise_levels: list[float] | tuple[float, ...] | None = None,
    kind: str | None = None,
    kernel_size: int = 15,
    threshold: float = 0.01,
    wiener_k: float = 0.01,
):
    """Run restoration benchmarks across multiple blur and noise configurations."""
    # Handle backward compatibility for kind="Blur" or kind="Noise"
    if sigmas is None and noise_levels is None and kind is not None:
        if kind == "Noise":
            sigmas = (3.0,)
            noise_levels = (0.0, 0.01, 0.03, 0.05, 0.1)
        else:
            sigmas = (1.0, 2.0, 3.0, 5.0, 7.0)
            noise_levels = (0.0,)
    else:
        if sigmas is None:
            sigmas = (1.0, 2.0, 3.0, 5.0)
        if noise_levels is None:
            noise_levels = (0.0, 0.01)

    sigmas_list = [float(s) for s in sigmas]
    noise_list = [float(n) for n in noise_levels]

    def task(context):
        records = []
        total = len(sigmas_list) * len(noise_list) * 2
        done = 0
        rng = np.random.default_rng(42)

        try:
            for s_idx, sigma in enumerate(sigmas_list):
                # Check for cancellation before expensive operations
                context.check_cancelled()

                otf = gaussian_otf(image.shape[:2], kernel_size, sigma)
                blurred_base = gaussian_blur(image, kernel_size, sigma)

                for n_idx, noise in enumerate(noise_list):
                    context.check_cancelled()

                    if noise > 0.0:
                        degraded = add_gaussian_noise(blurred_base, noise, rng)
                    else:
                        degraded = blurred_base

                    for method in ("Inverse", "Wiener"):
                        context.check_cancelled()
                        pct = int(round(done / total * 100)) if total > 0 else 0
                        context.report(
                            pct,
                            f"Running experiments... (σ = {sigma:g}, noise = {noise:g}) — Method: {method}",
                        )

                        start = time.perf_counter()
                        if method == "Inverse":
                            restored = inverse_restore(degraded, otf, threshold)[0]
                        else:
                            restored = wiener_restore(degraded, otf, wiener_k)[0]
                        elapsed = time.perf_counter() - start

                        metrics = image_metrics(image, restored)
                        done += 1

                        records.append({
                            "#": done,
                            "Sigma": sigma,
                            "Noise": noise,
                            "Method": method,
                            "MSE": float(metrics["MSE"]),
                            "PSNR": float(metrics["PSNR"]),
                            "SSIM": float(metrics["SSIM"]),
                            "Time": float(elapsed),
                            "Level": sigma,
                            "Experiment": "Blur" if len(noise_list) == 1 and noise_list[0] == 0.0 else "Combined",
                        })

            context.report(100, f"Completed {total} experiment evaluations successfully")
        except Exception:
            # If cancelled or interrupted, return the partial records collected so far
            if records:
                return pd.DataFrame(records)
            raise

        return pd.DataFrame(records)

    return task

