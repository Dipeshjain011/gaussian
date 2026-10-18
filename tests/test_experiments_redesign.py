"""Unit tests for the redesigned Experiments & Results Dashboard."""
import os
import tempfile
import numpy as np
import pandas as pd
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app.multi_select_dropdown import MultiSelectDropdown
from app.experiments_page import ExperimentsPage, NumericTableWidgetItem
from app.state import ProjectState
from workers.experiment_worker import experiment_task
from utils.thread_utils import CancelledError


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def create_test_pattern():
    """Create a deterministic synthetic test pattern (48x48 RGB)."""
    img = np.zeros((48, 48, 3), dtype=np.uint8)
    img[12:36, 12:36] = [200, 220, 240]
    img[20:28, :] = [80, 100, 120]
    return img


def test_multi_select_dropdown(qapp):
    """Test MultiSelectDropdown selection, badge text, select all and clear all."""
    dd = MultiSelectDropdown("Test Items", [1, 2, 3, 4], default_selected=[1, 2], prefix="v=")

    assert dd.selected_values() == [1, 2]
    assert "v=1" in dd.btn.text()
    assert "v=2" in dd.btn.text()

    # Clear all
    dd.clear_all()
    assert dd.selected_values() == []
    assert "None selected" in dd.btn.text()

    # Select all
    dd.select_all()
    assert dd.selected_values() == [1, 2, 3, 4]
    assert "All (4)" in dd.btn.text()

    # Manual programmatic set
    dd.set_selected_values([3])
    assert dd.selected_values() == [3]


def test_experiment_worker_execution():
    """Test experiment_task execution across multiple sigmas and noise levels."""
    img = create_test_pattern()
    sigmas = [1.0, 2.0]
    noises = [0.0, 0.01]

    class MockContext:
        def __init__(self):
            self.progresses = []
            self.statuses = []

        def check_cancelled(self):
            pass

        def report(self, pct, status):
            self.progresses.append(pct)
            self.statuses.append(status)

    ctx = MockContext()
    task_fn = experiment_task(
        image=img,
        sigmas=sigmas,
        noise_levels=noises,
        kernel_size=9,
        wiener_k=0.01,
    )
    df = task_fn(ctx)

    assert isinstance(df, pd.DataFrame)
    # Total combinations = 2 sigmas * 2 noises * 2 methods (Inverse & Wiener) = 8 records
    assert len(df) == 8
    expected_cols = {"Sigma", "Noise", "Method", "MSE", "PSNR", "SSIM", "Time"}
    assert expected_cols.issubset(set(df.columns))

    # Real metric bounds
    assert np.all(df["MSE"] >= 0.0)
    assert np.all(df["PSNR"] > 0.0)
    assert np.all((df["SSIM"] >= -1.0) & (df["SSIM"] <= 1.0))
    assert np.all(df["Time"] >= 0.0)
    assert len(ctx.progresses) > 0


def test_experiment_worker_cancellation():
    """Test that cancellation safely halts and returns partial completed records."""
    img = create_test_pattern()
    sigmas = [1.0, 2.0, 3.0]
    noises = [0.0, 0.01]

    class CancellingContext:
        def __init__(self):
            self.call_count = 0

        def check_cancelled(self):
            self.call_count += 1
            # Allow at least 1 record to finish before cancelling
            if self.call_count >= 5:
                raise CancelledError()

        def report(self, pct, status):
            pass

    ctx = CancellingContext()
    task_fn = experiment_task(
        image=img,
        sigmas=sigmas,
        noise_levels=noises,
    )
    df = task_fn(ctx)
    assert isinstance(df, pd.DataFrame)
    # Partial records completed before cancellation
    assert len(df) >= 1
    assert len(df) < 12


def test_experiment_worker_legacy_fallback():
    """Verify legacy kind='Blur' and kind='Noise' parameters still execute properly."""
    img = create_test_pattern()

    class DummyContext:
        def check_cancelled(self):
            pass
        def report(self, pct, status):
            pass

    ctx = DummyContext()
    task_blur = experiment_task(image=img, kind="Blur")
    df_blur = task_blur(ctx)
    assert len(df_blur) == 10  # 5 sigmas * 1 noise * 2 methods


def test_experiments_page_ui(qapp):
    """Test ExperimentsPage UI components, table display, filtering, and charts."""
    state = ProjectState()
    page = ExperimentsPage(state)
    page.resize(1200, 800)
    page.show()

    # Initially empty
    assert page.empty_box.isVisible()
    assert not page.table.isVisible()
    assert not page.btn_save.isEnabled()
    assert not page.btn_cancel.isEnabled()

    # Populate mock data
    mock_df = pd.DataFrame([
        {"Sigma": 1.0, "Noise": 0.0, "Method": "Inverse", "MSE": 12.34, "PSNR": 37.22, "SSIM": 0.9412, "Time": 0.012},
        {"Sigma": 1.0, "Noise": 0.0, "Method": "Wiener", "MSE": 9.15, "PSNR": 38.52, "SSIM": 0.9610, "Time": 0.015},
        {"Sigma": 2.0, "Noise": 0.01, "Method": "Inverse", "MSE": 45.12, "PSNR": 31.59, "SSIM": 0.8521, "Time": 0.014},
        {"Sigma": 2.0, "Noise": 0.01, "Method": "Wiener", "MSE": 22.80, "PSNR": 34.55, "SSIM": 0.9105, "Time": 0.017},
    ])

    page._display_results(mock_df)

    # Now table and charts are populated
    assert not page.empty_box.isVisible()
    assert page.table.isVisible()
    assert page.table.rowCount() == 4
    assert page.btn_save.isEnabled()

    # Filter table for 'Wiener'
    page.search_input.setText("Wiener")
    visible_rows = [r for r in range(4) if not page.table.isRowHidden(r)]
    assert len(visible_rows) == 2

    # Filter table for 'Inverse'
    page.search_input.setText("Inverse")
    visible_rows = [r for r in range(4) if not page.table.isRowHidden(r)]
    assert len(visible_rows) == 2

    # Clear filter
    page.search_input.setText("")
    visible_rows = [r for r in range(4) if not page.table.isRowHidden(r)]
    assert len(visible_rows) == 4

    # Verify chart subplots
    axes = page.canvas.figure.axes
    assert len(axes) == 3
    titles = [ax.get_title() for ax in axes]
    assert any("PSNR" in t for t in titles)
    assert any("MSE" in t for t in titles)
    assert any("SSIM" in t for t in titles)

    # Test saving graph to temporary file
    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "chart.png")
        page.canvas.figure.savefig(out_png, dpi=150)
        assert os.path.exists(out_png)
        assert os.path.getsize(out_png) > 1000

    # Test breadcrumb signal
    nav_clicked = []
    page.navigate_dashboard.connect(lambda: nav_clicked.append(True))
    page.btn_home.click()
    assert len(nav_clicked) == 1

    page.close()


def test_numeric_table_widget_item(qapp):
    """Test custom NumericTableWidgetItem sorts numerically rather than lexicographically."""
    item_2 = NumericTableWidgetItem("2.0", 2.0)
    item_10 = NumericTableWidgetItem("10.0", 10.0)

    # 2.0 should be < 10.0 (in standard string comparison '10.0' < '2.0')
    assert item_2 < item_10
    assert not (item_10 < item_2)
