"""Tests for Restoration Comparison background worker, cancellation, and UI freeze prevention."""
import os
import sys
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.comparison_page import ComparisonPage
from workers.comparison_worker import comparison_task
from utils.thread_utils import CancelledError


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def create_test_pattern(shape=(64, 64, 3)):
    img = np.zeros(shape, dtype=np.uint8)
    img[16:48, 16:48] = [200, 210, 220]
    img[24:40, 24:40] = [80, 90, 100]
    return img


class MockContext:
    def __init__(self):
        self.progresses = []
        self.statuses = []
        self._cancelled = False

    def check_cancelled(self):
        if self._cancelled:
            raise CancelledError("Operation cancelled.")

    def report(self, pct, msg):
        self.check_cancelled()
        self.progresses.append(pct)
        self.statuses.append(msg)


def test_comparison_task_controlled_execution():
    """Test worker task execution in controlled (synthetic ground truth) mode."""
    img = create_test_pattern()
    ctx = MockContext()

    task_fn = comparison_task(
        image=img,
        kernel_size=9,
        sigma=2.0,
        noise_level=0.01,
        controlled=True,
        threshold=0.08,
        wiener_k=0.03,
    )
    result = task_fn(ctx)

    assert isinstance(result, dict)
    assert result["controlled"] is True
    assert result["degraded"] is not None
    assert result["otf"] is not None
    assert result["inverse"] is not None
    assert result["wiener"] is not None
    assert result["inverse"].shape == img.shape
    assert result["wiener"].shape == img.shape

    # Timing metrics
    assert result["inverse_time"] > 0
    assert result["wiener_time"] > 0
    assert result["total_time"] > 0

    # Quality metrics
    assert result["degraded_metrics"] is not None
    assert result["inverse_metrics"] is not None
    assert result["wiener_metrics"] is not None
    for m in (result["degraded_metrics"], result["inverse_metrics"], result["wiener_metrics"]):
        assert "MSE" in m
        assert "PSNR" in m
        assert "SSIM" in m
        assert "MAE" in m
        assert m["MSE"] >= 0
        assert m["PSNR"] > 0
        assert -1.0 <= m["SSIM"] <= 1.0

    # Progress reporting
    assert len(ctx.progresses) >= 5
    assert ctx.progresses[-1] == 100


def test_comparison_task_uncontrolled_execution():
    """Test worker task execution in uncontrolled (real-blurred observation) mode."""
    img = create_test_pattern()
    ctx = MockContext()

    task_fn = comparison_task(
        image=img,
        kernel_size=9,
        sigma=2.0,
        noise_level=0.0,
        controlled=False,
        threshold=0.08,
        wiener_k=0.03,
    )
    result = task_fn(ctx)

    assert result["controlled"] is False
    assert result["inverse"] is not None
    assert result["wiener"] is not None

    # Timings exist
    assert result["inverse_time"] > 0
    assert result["wiener_time"] > 0

    # Ground truth reference metrics are None (reported as N/A in UI)
    assert result["degraded_metrics"] is None
    assert result["inverse_metrics"] is None
    assert result["wiener_metrics"] is None


def test_comparison_task_cancellation():
    """Test that cooperative cancellation raises CancelledError before expensive operations."""
    img = create_test_pattern()
    ctx = MockContext()

    task_fn = comparison_task(
        image=img,
        kernel_size=9,
        sigma=2.0,
        noise_level=0.0,
        controlled=True,
    )

    # Cancel immediately
    ctx._cancelled = True
    with pytest.raises(CancelledError):
        task_fn(ctx)


def test_comparison_page_busy_ui_state(qapp):
    """Test that ComparisonPage toggles controls appropriately when busy."""
    window = MainWindow()
    page = window.comparison_page

    assert page.run_btn.isEnabled()
    assert page.cancel_btn.isHidden()
    assert page.progress_bar.isHidden()

    # Trigger busy=True
    page._on_busy(True)
    assert not page.run_btn.isEnabled()
    assert not page.cancel_btn.isHidden()
    assert page.cancel_btn.isEnabled()
    assert not page.progress_bar.isHidden()
    assert not page.kernel_input.isEnabled()
    assert not page.sigma_input.isEnabled()
    assert not page.noise_input.isEnabled()

    # Trigger busy=False
    page._on_busy(False)
    assert page.run_btn.isEnabled()
    assert page.cancel_btn.isHidden()
    assert page.progress_bar.isHidden()
    assert page.kernel_input.isEnabled()
    assert page.sigma_input.isEnabled()
    assert page.noise_input.isEnabled()


def test_comparison_page_progress_and_cancel_slots(qapp):
    """Test progress reporting and cancellation handlers."""
    window = MainWindow()
    page = window.comparison_page

    page._on_progress(45, "Executing inverse filter...")
    assert page.progress_bar.value() == 45
    assert page.status_lbl.text() == "Executing inverse filter..."

    page._on_cancelled()
    assert "cancelled" in page.status_lbl.text().lower()


def test_comparison_page_uncontrolled_table_rendering(qapp):
    """Test table and chart display when ground truth reference is unavailable."""
    window = MainWindow()
    page = window.comparison_page
    img = create_test_pattern()

    page.state.data.original = img
    page.state.data.controlled = False
    page.refresh()

    # Verify table shows N/A for metrics
    assert page.table.item(1, 1).text() == "N/A"
    assert page.table.item(2, 1).text() == "N/A"
    assert page.table.item(3, 1).text() == "N/A"

    # Verify gallery cards
    assert page.card_original.card_title == "Sharp Reference Unavailable"
    assert page.card_reference.card_title == "No True Reference"


def test_main_window_close_event_safe_cleanup(qapp):
    """Test that MainWindow.closeEvent safely cancels running tasks."""
    window = MainWindow()
    page = window.comparison_page

    class MockEvent:
        def __init__(self):
            self.accepted = False
        def accept(self):
            self.accepted = True

    event = MockEvent()
    window.closeEvent(event)
    assert event.accepted is True
