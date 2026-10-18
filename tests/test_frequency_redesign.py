"""Tests for the redesigned Frequency Analysis Dashboard and algorithms."""
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from app.frequency_page import FrequencyPage
from app.frequency_theory_dialog import FrequencyTheoryDialog
from app.state import ProjectState
from image_processing.frequency_domain import (
    apply_frequency_filter,
    array_to_colormap_rgb,
    calculate_spectral_metrics,
    compute_spectrum,
    generate_filter_transfer_function,
)
from workers.restoration_worker import frequency_task


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def create_test_pattern():
    """Create a deterministic synthetic test pattern (64x64 RGB)."""
    img = np.zeros((64, 64, 3), dtype=np.uint8)
    img[16:48, 16:48] = [200, 220, 240]
    img[28:36, :] = [80, 100, 120]
    return img


def test_transfer_functions_shapes_and_ranges():
    """Verify all filter transfer functions generate correct shapes, DC gain, and bounds."""
    shape = (64, 64)
    d0 = 20.0

    # Gaussian Low Pass
    h_glpf = generate_filter_transfer_function(shape, "Gaussian Low Pass", d0=d0)
    assert h_glpf.shape == shape
    assert np.all(h_glpf >= 0.0) and np.all(h_glpf <= 1.0)
    center = (32, 32)
    assert np.isclose(h_glpf[center], 1.0, atol=1e-3)

    # Gaussian High Pass
    h_ghpf = generate_filter_transfer_function(shape, "Gaussian High Pass", d0=d0)
    assert h_ghpf.shape == shape
    assert np.isclose(h_ghpf[center], 0.0, atol=1e-3)
    assert np.allclose(h_glpf + h_ghpf, 1.0, atol=1e-3)

    # Butterworth Low Pass
    h_blpf = generate_filter_transfer_function(shape, "Butterworth Low Pass", d0=d0, order=2)
    assert h_blpf.shape == shape
    assert np.isclose(h_blpf[center], 1.0, atol=1e-3)

    # Butterworth High Pass
    h_bhpf = generate_filter_transfer_function(shape, "Butterworth High Pass", d0=d0, order=2)
    assert h_bhpf.shape == shape
    assert np.isclose(h_bhpf[center], 0.0, atol=1e-3)

    # Ideal Low Pass
    h_ilpf = generate_filter_transfer_function(shape, "Ideal Low Pass", d0=d0)
    assert h_ilpf.shape == shape
    assert np.isclose(h_ilpf[center], 1.0)
    assert np.all(np.isin(h_ilpf, [0.0, 1.0]))


def test_spectrum_modes_and_transforms():
    """Test spectrum computation across modes and transform types."""
    img = create_test_pattern()

    # DFT modes
    for mode in ("Log Magnitude", "Magnitude", "Phase Spectrum", "Power Spectrum"):
        spec = compute_spectrum(img, transform_type="DFT (Fourier)", mode=mode)
        assert spec.shape == (64, 64)
        assert np.all(np.isfinite(spec))

    # DCT modes
    spec_dct = compute_spectrum(img, transform_type="DCT (Cosine)", mode="Log Magnitude")
    assert spec_dct.shape == (64, 64)
    assert np.all(np.isfinite(spec_dct))


def test_frequency_filtering_pipeline():
    """Test filtering an image in the frequency domain with centered transfer function."""
    img = create_test_pattern()
    h = generate_filter_transfer_function(img.shape[:2], "Gaussian Low Pass", d0=15.0)
    filtered = apply_frequency_filter(img, h)

    assert filtered.shape == img.shape
    assert filtered.dtype == np.uint8
    assert np.all(np.isfinite(filtered))


def test_spectral_metrics_and_colormap():
    """Verify spectral roll-off metric computation and RGB colormap rendering."""
    img = create_test_pattern()
    ref_spec = compute_spectrum(img, mode="Log Magnitude")
    deg_img = apply_frequency_filter(img, generate_filter_transfer_function(img.shape[:2], d0=10.0))
    deg_spec = compute_spectrum(deg_img, mode="Log Magnitude")

    metrics = calculate_spectral_metrics(ref_spec, deg_spec, d0=10.0)
    assert "cutoff_d0" in metrics
    assert "hf_attenuation_pct" in metrics
    assert metrics["hf_attenuation_pct"] >= 0.0

    # Colormap conversion
    rgb = array_to_colormap_rgb(ref_spec, "magma")
    assert rgb.shape == (64, 64, 3)
    assert rgb.dtype == np.uint8


def test_frequency_page_initialization_and_ui(qapp):
    """Test that FrequencyPage initializes with input pill, options, and cards."""
    state = ProjectState()
    page = FrequencyPage(state)

    assert page.card_original is not None
    assert page.card_orig_spectrum is not None
    assert page.card_h_transfer is not None
    assert page.card_degraded is not None
    assert page.card_deg_spectrum is not None
    assert page.card_restoration_resp is not None

    # Check breadcrumb navigation signal
    navigated = []
    page.navigate_dashboard.connect(lambda: navigated.append(True))
    # Find home button
    home_btn = page.findChild(type(page.btn_theory), "crumbLink")
    if home_btn:
        home_btn.click()
        assert len(navigated) == 1

    # Check theory dialog
    theory_dlg = FrequencyTheoryDialog(page)
    assert theory_dlg.windowTitle() == "Frequency Domain Analysis & Filtering Theory"


def test_frequency_task_worker_and_render(qapp):
    """Test full asynchronous frequency worker output and result rendering."""
    state = ProjectState()
    page = FrequencyPage(state)
    img = create_test_pattern()
    page._set_active_image(img, "test_pattern.png")

    class DummyContext:
        def report(self, val, msg):
            pass

    task_fn = frequency_task(
        original=img,
        degraded=None,
        otf=None,
        kernel=15,
        sigma=3.0,
        response=None,
        transform_type="DFT (Fourier)",
        spectrum_mode="Log Magnitude",
        filter_type="Gaussian Low Pass",
        d0=25.0,
        cmap="magma",
    )

    result = task_fn(DummyContext())
    assert "original_spectrum_rgb" in result
    assert "degraded_spectrum_rgb" in result
    assert "h_transfer_rgb" in result
    assert "response_rgb" in result
    assert "metrics" in result

    # Pass result to page renderer
    page._on_result(result)

    # Verify that cards have active images
    assert page.card_original.image is not None
    assert page.card_orig_spectrum.image is not None
    assert page.card_h_transfer.image is not None
    assert page.card_degraded.image is not None
    assert page.card_deg_spectrum.image is not None
    assert page.card_restoration_resp.image is not None
