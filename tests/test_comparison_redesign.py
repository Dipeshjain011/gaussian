"""Tests for redesigned DIP Studio Restoration Comparison Page."""
import os
import tempfile
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.comparison_page import ComparisonPage
from app.comparison_gallery_card import ComparisonGalleryCard


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_comparison_page_initialization(qapp):
    window = MainWindow()
    page = window.comparison_page
    assert isinstance(page, ComparisonPage)

    # 1. Breadcrumbs
    assert page.home_link.text() == "Home"
    assert page.restoration_link.text() == "Restoration Lab"

    # Test breadcrumb signal emissions
    dash_events = []
    page.navigate_dashboard.connect(lambda: dash_events.append(True))
    page.home_link.click()
    assert len(dash_events) == 1

    rest_events = []
    page.navigate_restoration.connect(lambda: rest_events.append(True))
    page.restoration_link.click()
    assert len(rest_events) == 1

    # 2. Export Button
    assert page.export_btn is not None
    assert "Export Comparison" in page.export_btn.text()

    # 3. Settings Controls and Defaults
    assert page.settings_card is not None
    assert page.degradation_combo.currentText() == "Gaussian Blur"
    assert page.kernel_input.value() == 15
    assert abs(page.sigma_input.value() - 3.0) < 1e-4
    assert abs(page.noise_input.value() - 0.0) < 1e-4
    assert "Run Comparison" in page.run_btn.text()

    # 4. Five-Card Gallery
    gallery_cards = [
        page.card_original,
        page.card_degraded,
        page.card_inverse,
        page.card_wiener,
        page.card_reference,
    ]
    for card in gallery_cards:
        assert isinstance(card, ComparisonGalleryCard)
        assert not card.placeholder_widget.isHidden()
        assert card.image_label.isHidden()

    assert page.card_original.card_title == "Original Image"
    assert page.card_degraded.card_title == "Blurred / Degraded"
    assert page.card_inverse.card_title == "Inverse Filter"
    assert page.card_wiener.card_title == "Wiener Filter"
    assert page.card_reference.card_title == "True Reference"

    # 5. Quantitative Table Headers
    assert page.table.rowCount() == 4
    assert page.table.columnCount() == 6
    expected_headers = ["Method", "MSE ↓", "PSNR (dB) ↑", "SSIM ↑", "MAE ↓", "Time (s) ↓"]
    for col, expected in enumerate(expected_headers):
        item = page.table.horizontalHeaderItem(col)
        assert item is not None
        assert item.text() == expected

    # 6. Performance Chart
    assert page.canvas is not None
    assert page.canvas.figure is not None


def test_run_comparison_pipeline_and_metrics(qapp):
    window = MainWindow()
    page = window.comparison_page

    # Supply sample test image to state
    test_img = np.zeros((64, 64), dtype=np.uint8)
    test_img[16:48, 16:48] = 200
    test_img[24:40, 24:40] = 80

    page.state.data.original = test_img
    page.state.data.path = "sample_test.png"
    page.state.data.controlled = True
    page.refresh()

    # Verify pill updated
    assert "sample_test.png" in page.pill_name.text()
    assert "64 × 64" in page.pill_meta.text()

    # Execute Run Comparison
    page.run_comparison()

    d = page.state.data
    assert d.degraded is not None
    assert d.inverse is not None
    assert d.wiener is not None
    assert d.inverse_metrics is not None
    assert d.wiener_metrics is not None
    assert "MAE" in d.inverse_metrics
    assert "MAE" in d.wiener_metrics
    assert d.inverse_time is not None
    assert d.wiener_time is not None

    # Verify all 5 cards have images populated
    for card in [
        page.card_original,
        page.card_degraded,
        page.card_inverse,
        page.card_wiener,
        page.card_reference,
    ]:
        assert card.image is not None
        assert card.placeholder_widget.isHidden()
        assert not card.image_label.isHidden()

    # Verify table values are populated
    # Row 0: Reference
    assert page.table.item(0, 0).text().strip() == "Original (Reference)"
    assert page.table.item(0, 1).text() == "0.0000"
    assert page.table.item(0, 2).text() == "—"
    assert page.table.item(0, 3).text() == "1.0000"
    assert page.table.item(0, 4).text() == "0.0000"

    # Row 1: Degraded
    assert float(page.table.item(1, 1).text()) > 0
    # Row 2: Inverse
    assert float(page.table.item(2, 1).text()) > 0
    # Row 3: Wiener
    assert float(page.table.item(3, 1).text()) > 0

    # Verify chart updated with 3 subplots
    axes = page.canvas.figure.axes
    assert len(axes) == 3


def test_uncontrolled_real_mode_metrics(qapp):
    window = MainWindow()
    page = window.comparison_page

    test_img = np.zeros((64, 64), dtype=np.uint8)
    test_img[10:50, 10:50] = 180

    page.state.data.original = test_img
    page.state.data.controlled = False
    page.refresh()

    # In real mode without ground truth, metrics report N/A
    assert page.table.item(1, 1).text() == "N/A"
    assert page.table.item(2, 1).text() == "N/A"
    assert page.table.item(3, 1).text() == "N/A"
