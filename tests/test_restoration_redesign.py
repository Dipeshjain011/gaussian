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
