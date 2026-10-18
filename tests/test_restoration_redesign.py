"""Tests for redesigned DIP Studio Image Restoration Page and Components."""
import pytest
from PySide6.QtWidgets import QApplication
from app.main_window import MainWindow
from app.restoration_page import RestorationPage
from app.restoration_card import RestorationResultCard


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_restoration_page_initialization(qapp):
    window = MainWindow()
    page = window.restoration_page
    assert isinstance(page, RestorationPage)

    # 1. Breadcrumb & Header
    assert page.breadcrumb_home.text() == "DIP Studio"
    breadcrumb_clicked = []
    page.back_to_dashboard.connect(lambda: breadcrumb_clicked.append(True))
    page.breadcrumb_home.click()
    assert len(breadcrumb_clicked) == 1

    # 2. Settings Panel & Controls
    assert page.settings_card is not None
    assert page.mode.count() == 2
    assert "Synthetic" in page.mode.itemText(0)
    assert "Real blurred" in page.mode.itemText(1)
    assert page.choose.text() == "Choose Image"
    assert page.clear.text() == "Clear"

    # 3. Two-Column Parameter Defaults
    assert page.kernel.currentText() == "15"
    assert abs(page.sigma.value() - 3.0) < 1e-4
    assert abs(page.noise.value() - 0.0) < 1e-4
    assert abs(page.threshold.value() - 0.08) < 1e-4
    assert abs(page.wiener_k.value() - 0.03) < 1e-4

    # 4. Action Buttons (Horizontal Row)
    assert page.blur_btn.text() == "Apply Gaussian Blur"
    assert page.noise_btn.text() == "Apply Noise"
    assert page.inverse_btn.text() == "Restore with Inverse Filter"
    assert page.wiener_btn.text() == "Restore with Wiener Filter"
    assert page.blur_btn.isEnabled()

    # 5. Status Strip
    assert "No image selected" in page.status_label.text()

    # 6. Four Horizontal Result Cards
    assert isinstance(page.original_card, RestorationResultCard)
    assert isinstance(page.degraded_card, RestorationResultCard)
    assert isinstance(page.inverse_card, RestorationResultCard)
    assert isinstance(page.wiener_card, RestorationResultCard)

    assert page.original_card.card_title == "Original / Input"
    assert page.degraded_card.card_title == "Blurred / Degraded"
    assert page.inverse_card.card_title == "Inverse Filter Result"
    assert page.wiener_card.card_title == "Wiener Filter Result"

    # Initial empty state has placeholder visible
    assert not page.original_card.placeholder_widget.isHidden()
    assert page.original_card.viewport_container.isHidden()
    assert "Choose an image" in page.original_card.helper_text
    assert "Apply Gaussian blur" in page.degraded_card.helper_text
    assert "Inverse Filter" in page.inverse_card.helper_text
    assert "Wiener Filter" in page.wiener_card.helper_text


def test_restoration_mode_switching(qapp):
    window = MainWindow()
    page = window.restoration_page

    # Switch to Real blurred mode
    page.mode.setCurrentIndex(1)
    assert page.blur_btn.isEnabled() is False
    assert "Real blurred mode" in page.model_note.text()

    # Switch back to Synthetic mode
    page.mode.setCurrentIndex(0)
    assert page.blur_btn.isEnabled() is True
    assert "Synthetic mode" in page.model_note.text()


def test_clear_all_resets_state(qapp):
    window = MainWindow()
    page = window.restoration_page

    page.clear_all()
    assert page.state.data.original is None
    assert page.state.data.degraded is None
    assert "No image selected" in page.status_label.text()
    assert not page.original_card.placeholder_widget.isHidden()


def test_ctrl_k_search_shortcut(qapp):
    window = MainWindow()
    window.show()
    qapp.processEvents()
    assert window.search_shortcut is not None
    assert window.search_shortcut.key().toString() == "Ctrl+K"

    # Trigger shortcut action
    window._focus_search()
    qapp.processEvents()
    assert window.search_input.hasFocus()
    window.close()


def test_parameter_controls_synchronization_and_nudge(qapp):
    """Test slider-spinbox synchronization, nudge buttons, and reset defaults."""
    window = MainWindow()
    page = window.restoration_page

    # 1. Sigma synchronization
    page.param_sigma.spinbox.setValue(4.50)
    assert abs(page.param_sigma.slider.value() - 450) < 2
    page.param_sigma.slider.setValue(220)
    assert abs(page.param_sigma.spinbox.value() - 2.20) < 1e-3

    # Nudge buttons
    cur = page.param_sigma.value()
    page.param_sigma.btn_plus.click()
    assert abs(page.param_sigma.value() - (cur + 0.1)) < 1e-3
    page.param_sigma.btn_minus.click()
    assert abs(page.param_sigma.value() - cur) < 1e-3

    # 2. Noise synchronization
    page.param_noise.spinbox.setValue(0.050)
    assert abs(page.param_noise.slider.value() - 50) < 2

    # 3. Threshold synchronization
    page.param_threshold.spinbox.setValue(0.1200)
    assert abs(page.param_threshold.slider.value() - 1200) < 2

    # 4. Wiener K synchronization
    page.param_wiener_k.spinbox.setValue(0.070000)
    assert abs(page.param_wiener_k.slider.value() - 70000) < 2

    # 5. Reset Parameters to defaults
    page.kernel.setCurrentText("7")
    page.btn_reset_params.click()
    assert page.kernel.currentText() == "15"
    assert abs(page.param_sigma.value() - 3.0) < 1e-3
    assert abs(page.param_noise.value() - 0.0) < 1e-3
    assert abs(page.param_threshold.value() - 0.08) < 1e-3
    assert abs(page.param_wiener_k.value() - 0.03) < 1e-3


def test_workflow_step_indicator_and_metadata_panel(qapp):
    """Test dynamic workflow step tracking and image metadata extraction."""
    import numpy as np
    window = MainWindow()
    page = window.restoration_page

    # Initial: Step 1 is active, 2-4 pending
    assert page.meta_labels["meta_filename"].text() == "—"

    # Step 1: Image Loaded
    synth_img = np.zeros((120, 80, 3), dtype=np.uint8)
    page.state.data.original = synth_img
    page.state.data.path = "sample_test_image.png"
    page.state.data.controlled = True
    page.refresh()

    assert page.meta_labels["meta_filename"].text() == "sample_test_image.png"
    assert page.meta_labels["meta_dims"].text() == "80 × 120 px"
    assert "RGB" in page.meta_labels["meta_channels"].text()
    assert "uint8" in page.meta_labels["meta_dtype"].text()

    # Step 2: Blurred
    page.state.data.degraded = synth_img.copy()
    page.refresh()

    # Step 3: Noise applied
    page.state.data.noise = 0.02
    page.refresh()

    # Step 4: Restored
    page.state.data.inverse = synth_img.copy()
    page.state.data.inverse_metrics = {"PSNR": 34.20, "SSIM": 0.912}
    page.refresh()
    assert "PSNR: 34.20 dB" in page.inverse_card.title_label.text()

    # Reset views
    page.btn_reset_views.click()

