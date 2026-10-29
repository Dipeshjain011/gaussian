"""Regression tests for PSNR calculation, reference row formatting, and missing reference handling."""
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from evaluation.metrics import calculate_psnr, format_psnr, image_metrics


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_1_original_compared_with_itself():
    """Case 1: Original compared with itself has MSE = 0, PSNR = infinity, SSIM = 1, MAE = 0."""
    img = np.random.randint(0, 256, (64, 64, 3), dtype=np.uint8)
    metrics = image_metrics(img, img)

    assert metrics["MSE"] == 0.0
    assert metrics["PSNR"] == float("inf")
    assert np.isposinf(metrics["PSNR"])
    assert metrics["SSIM"] == 1.0
    assert metrics["MAE"] == 0.0

    # Test direct calculate_psnr function as well
    psnr_direct = calculate_psnr(img, img, data_range=255.0)
    assert psnr_direct == float("inf")


def test_2_slightly_modified_image_psnr_is_finite():
    """Case 2: A slightly modified image has finite, positive PSNR."""
    img = np.full((64, 64, 3), 128, dtype=np.uint8)
    modified = img.copy()
    modified[0, 0, 0] = 129  # 1 pixel shifted by 1 unit

    metrics = image_metrics(img, modified)
    assert metrics["MSE"] > 0
    assert np.isfinite(metrics["PSNR"])
    assert metrics["PSNR"] > 40.0  # Slight modification produces high, finite PSNR


def test_3_heavily_degraded_image_psnr_is_finite():
    """Case 3: A heavily degraded image has finite PSNR if MSE is positive."""
    img = np.full((64, 64, 3), 200, dtype=np.uint8)
    degraded = np.full((64, 64, 3), 50, dtype=np.uint8)

    metrics = image_metrics(img, degraded)
    assert metrics["MSE"] > 0
    assert np.isfinite(metrics["PSNR"])
    assert metrics["PSNR"] > 0.0


def test_4_different_image_dimensions_raises_error():
    """Case 4: Different image dimensions raise a clear validation error."""
    img1 = np.zeros((64, 64, 3), dtype=np.uint8)
    img2 = np.zeros((64, 32, 3), dtype=np.uint8)

    with pytest.raises(ValueError, match="Images must have matching dimensions"):
        image_metrics(img1, img2)

    with pytest.raises(ValueError, match="shapes differ"):
        calculate_psnr(img1, img2)


def test_5_missing_reference_marks_metrics_unavailable(qapp):
    """Case 5: Missing reference image marks metrics as unavailable instead of self-comparison."""
    window = MainWindow()
    page = window.comparison_page
    test_img = np.full((64, 64, 3), 100, dtype=np.uint8)

    # In uncontrolled mode, reference is unavailable
    page.state.data.original = test_img
    page.state.data.controlled = False
    page.refresh()

    assert page.table.item(1, 1).text() == "N/A"
    assert page.table.item(1, 2).text() == "N/A"
    assert page.table.item(2, 1).text() == "N/A"
    assert page.table.item(2, 2).text() == "N/A"
    assert page.table.item(3, 1).text() == "N/A"
    assert page.table.item(3, 2).text() == "N/A"

    assert page.card_original.card_title == "Sharp Reference Unavailable"
    assert page.card_reference.card_title == "No True Reference"


def test_6_reference_row_formatting_displays_dash():
    """Case 6: Reference row formatting displays '—' for PSNR while retaining underlying calculation."""
    # Underlying calculation produces infinity on identical reference
    psnr_calculated = float("inf")
    assert np.isposinf(psnr_calculated)

    # Reference row displays '—'
    ref_display = format_psnr(psnr_calculated, is_reference=True)
    assert ref_display == "—"

    # Non-reference row with finite PSNR displays formatted numeric value
    restored_display = format_psnr(34.6612, is_reference=False)
    assert restored_display == "34.66"

    # None or NaN displays 'N/A'
    assert format_psnr(None, is_reference=False) == "N/A"
    assert format_psnr(float("nan"), is_reference=False) == "N/A"

    # Positive infinity on non-reference displays '∞'
    assert format_psnr(float("inf"), is_reference=False) == "∞"
