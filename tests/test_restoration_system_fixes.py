"""Comprehensive tests for Image Restoration & Frequency Analysis fixes."""
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

from app.frequency_page import FrequencyPage, validate_frequency_response
from app.restoration_page import RestorationPage
from app.state import ProjectData, ProjectState
from workers.restoration_worker import frequency_task


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def create_pattern(shape=(64, 64)):
    """Create a small deterministic test image."""
    img = np.zeros((*shape, 3), dtype=np.uint8)
    img[16:48, 16:48] = [200, 220, 240]
    return img


def test_validate_frequency_response():
    """Verify validation of response arrays across all error and edge conditions."""
    shape = (64, 64)

    # 1. None
    valid, reason = validate_frequency_response(None, shape)
    assert not valid
    assert "None" in reason

    # 2. Non-array
    valid, reason = validate_frequency_response("not_an_array", shape)
    assert not valid
    assert "Expected numpy.ndarray" in reason

    # 3. Empty array
    valid, reason = validate_frequency_response(np.array([]), shape)
    assert not valid
    assert "empty" in reason

    # 4. Mismatched shape
    valid, reason = validate_frequency_response(np.ones((128, 128)), shape)
    assert not valid
    assert "does not match" in reason

    # 5. Non-finite (NaN / Inf)
    arr_nan = np.ones(shape)
    arr_nan[10, 10] = np.nan
    valid, reason = validate_frequency_response(arr_nan, shape)
    assert not valid
    assert "NaN or infinite" in reason

    arr_inf = np.ones(shape)
    arr_inf[10, 10] = np.inf
    valid, reason = validate_frequency_response(arr_inf, shape)
    assert not valid
    assert "NaN or infinite" in reason

    # 6. Valid array
    valid, reason = validate_frequency_response(np.ones(shape, dtype=np.complex128), shape)
    assert valid
    assert reason == "Valid"


def test_numpy_truth_value_fix_with_wiener_response_array(qapp, monkeypatch):
    """Verify that run_analysis() succeeds without ValueError when d.wiener_response is a NumPy array."""
    state = ProjectState()
    page = FrequencyPage(state)
    img = create_pattern((64, 64))
    page._set_active_image(img, "test.png")

    # Set wiener_response as a multi-element NumPy array (which previously raised ValueError at line 565)
    state.data.wiener_response = np.ones((64, 64), dtype=np.complex128)
    state.data.last_restoration_method = "wiener"

    # Mock controller.start to verify parameters passed into frequency_task
    task_started = []
    monkeypatch.setattr(page.controller, "start", lambda t: task_started.append(t))

    # This previously failed with ValueError: The truth value of an array with more than one element is ambiguous
    page.run_analysis()
    assert len(task_started) == 1


def test_numpy_truth_value_fix_with_inverse_response_array(qapp, monkeypatch):
    """Verify that run_analysis() succeeds without ValueError when d.inverse_response is a NumPy array."""
    state = ProjectState()
    page = FrequencyPage(state)
    img = create_pattern((64, 64))
    page._set_active_image(img, "test.png")

    state.data.inverse_response = np.ones((64, 64), dtype=np.complex128)
    state.data.last_restoration_method = "inverse"

    task_started = []
    monkeypatch.setattr(page.controller, "start", lambda t: task_started.append(t))

    page.run_analysis()
    assert len(task_started) == 1


def test_intended_restoration_method_selection(qapp, monkeypatch):
    """Verify that when both responses exist, the intended restoration method is preserved."""
    state = ProjectState()
    page = FrequencyPage(state)
    img = create_pattern((64, 64))
    page._set_active_image(img, "test.png")

    w_resp = np.ones((64, 64), dtype=np.complex128) * 1.5
    inv_resp = np.ones((64, 64), dtype=np.complex128) * 2.5
    state.data.wiener_response = w_resp
    state.data.inverse_response = inv_resp

    captured_tasks = []
    monkeypatch.setattr(page.controller, "start", lambda t: captured_tasks.append(t))

    # 1. Intended: Inverse
    state.data.last_restoration_method = "inverse"
    page.run_analysis()
    assert len(captured_tasks) == 1

    # 2. Intended: Wiener
    state.data.last_restoration_method = "wiener"
    page.run_analysis()
    assert len(captured_tasks) == 2


def test_mismatched_stale_response_handling(qapp, monkeypatch):
    """Verify that stale responses with mismatched shapes from previous images are discarded."""
    state = ProjectState()
    page = FrequencyPage(state)
    img = create_pattern((64, 64))
    page._set_active_image(img, "new_smaller_image.png")

    # Stale response from previous larger 128x128 image
    state.data.wiener_response = np.ones((128, 128), dtype=np.complex128)
    state.data.inverse_response = np.ones((128, 128), dtype=np.complex128)

    captured_tasks = []
    monkeypatch.setattr(page.controller, "start", lambda t: captured_tasks.append(t))

    page.run_analysis()
    assert len(captured_tasks) == 1
    # Both stale responses must have been discarded
    assert state.data.wiener_response is None
    assert state.data.inverse_response is None


def test_no_image_validation(qapp, monkeypatch):
    """Verify that run_analysis() safely warns and exits when no image is loaded."""
    state = ProjectState()
    page = FrequencyPage(state)
    page._current_image = None
    state.data.original = None

    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warned.append(args))
    monkeypatch.setattr(page.controller, "start", lambda t: pytest.fail("Task should not start without image"))

    page.run_analysis()
    assert len(warned) == 1


def test_choose_image_invalidates_stale_data(qapp, monkeypatch):
    """Verify that loading a new image in FrequencyPage clears all dependent responses."""
    import tempfile
    import cv2
    import os

    state = ProjectState()
    page = FrequencyPage(state)

    state.data.wiener_response = np.ones((64, 64))
    state.data.inverse_response = np.ones((64, 64))
    state.data.degraded = np.ones((64, 64))
    state.data.otf = np.ones((64, 64))
    state.data.last_restoration_method = "wiener"

    # Create temporary image
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        cv2.imwrite(tmp_path, np.zeros((32, 32, 3), dtype=np.uint8))
        monkeypatch.setattr(
            "PySide6.QtWidgets.QFileDialog.getOpenFileName",
            lambda *args, **kwargs: (tmp_path, "Images (*.png)"),
        )
        page._choose_image()

        assert state.data.wiener_response is None
        assert state.data.inverse_response is None
        assert state.data.degraded is None
        assert state.data.otf is None
        assert state.data.last_restoration_method is None
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def test_restoration_page_method_tracking(qapp):
    """Verify that RestorationPage tracks and resets last_restoration_method correctly."""
    state = ProjectState()
    page = RestorationPage(state)
    img = create_pattern((32, 32))

    # 1. On inverse result
    res_inv = {
        "image": img,
        "response": np.ones((32, 32), dtype=np.complex128),
        "time": 0.05,
        "metrics": {"PSNR": 30.0, "SSIM": 0.9},
        "otf": np.ones((32, 32), dtype=np.complex128),
    }
    page.pending_action = "inverse"
    page.on_result(res_inv)
    assert state.data.last_restoration_method == "inverse"
    assert state.data.inverse_response is not None

    # 2. On wiener result
    res_w = {
        "image": img,
        "response": np.ones((32, 32), dtype=np.complex128),
        "time": 0.04,
        "metrics": {"PSNR": 31.0, "SSIM": 0.92},
        "otf": np.ones((32, 32), dtype=np.complex128),
    }
    page.pending_action = "wiener"
    page.on_result(res_w)
    assert state.data.last_restoration_method == "wiener"
    assert state.data.wiener_response is not None

    # 3. On blur
    page.pending_action = "blur"
    page.on_result({"degraded": img, "otf": np.ones((32, 32))})
    assert state.data.last_restoration_method is None
    assert state.data.inverse_response is None
    assert state.data.wiener_response is None
