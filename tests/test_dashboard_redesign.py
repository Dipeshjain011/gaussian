"""Tests for redesigned DIP Studio Dashboard UI and Top Navigation."""
import pytest
from PySide6.QtWidgets import QApplication
from app.main_window import MainWindow
from app.dashboard import DashboardPage, ToolCard, RestorationPreviewTile
from app.ui_icons import create_aperture_pixmap, create_theme_tool_icon, create_avatar_pixmap


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_main_window_initialization(qapp):
    window = MainWindow()
    assert window is not None
    assert "DIP Studio" in window.windowTitle()

    # Verify top navigation bar exists and is full width
    nav_bar = window.nav_bar
    assert nav_bar is not None
    assert nav_bar.objectName() == "topNavBar"

    # Verify 7 navigation buttons exist
    expected_nav_keys = [
        "dashboard",
        "restoration",
        "comparison",
        "frequency",
        "experiments",
        "export",
        "info",
    ]
    for key in expected_nav_keys:
        assert key in window.nav_buttons
        btn = window.nav_buttons[key]
        assert btn is not None

    # Verify Dashboard is active by default
    assert window.nav_buttons["dashboard"].property("active") == "true"
    assert window.nav_buttons["restoration"].property("active") == "false"


def test_top_navigation_switching(qapp):
    window = MainWindow()

    # Switch to Gaussian Blur Restoration
    window.switch_to_page("restoration")
    assert window.nav_buttons["restoration"].property("active") == "true"
    assert window.nav_buttons["dashboard"].property("active") == "false"
    assert window.main_stack.currentWidget() == window.restoration_page

    # Switch to Comparison
    window.switch_to_page("comparison")
    assert window.nav_buttons["comparison"].property("active") == "true"
    assert window.main_stack.currentWidget() == window.comparison_page

    # Switch back to Dashboard
    window.switch_to_page("dashboard")
    assert window.nav_buttons["dashboard"].property("active") == "true"
    assert window.main_stack.currentWidget() == window.dashboard_page


def test_dashboard_hero_card(qapp):
    window = MainWindow()
    dash = window.dashboard_page

    # Hero elements
    assert dash.hero_title.text() == "DIP Studio"
    assert "Digital Image Processing" in dash.hero_subtitle.text()
    assert "Gaussian blur removal" in dash.hero_desc.text()
    assert dash.restore_button is not None
    assert dash.docs_button is not None
    assert dash.hero_illustration is not None

    # Test clicking Open Gaussian Blur Restoration button
    dash.restore_button.click()
    assert window.main_stack.currentWidget() == window.restoration_page

    # Switch back to dashboard
    window.switch_to_page("dashboard")
    dash.docs_button.click()
    assert window.main_stack.currentWidget() == window.project_info_page


def test_dashboard_restoration_preview(qapp):
    window = MainWindow()
    dash = window.dashboard_page

    # 4 preview tiles in 2x2 grid
    assert len(dash.previews) == 4
    expected_titles = [
        "Original Image",
        "Blurred Image",
        "Inverse Filter Result",
        "Wiener Filter Result",
    ]
    for tile, expected_title in zip(dash.previews, expected_titles):
        assert tile.heading.text() == expected_title
        # Pixmap should be loaded from example image
        assert tile._pixmap is not None
        assert not tile._pixmap.isNull()

    # Test refresh button
    dash.refresh_btn.click()
    assert all(tile._pixmap is not None for tile in dash.previews)


def test_explore_dip_tools_cards(qapp):
    window = MainWindow()
    dash = window.dashboard_page

    # 6 tool cards
    assert len(dash.tool_cards) == 6
    expected_cards = [
        ("Basic Image Operations", "#2563eb"),
        ("Intensity Transformations", "#ea580c"),
        ("Image Enhancement", "#7c3aed"),
        ("Histogram Processing", "#059669"),
        ("Spatial Filtering", "#e11d48"),
        ("Edge Detection", "#0891b2"),
    ]

    for card, (title, color) in zip(dash.tool_cards, expected_cards):
        assert card.title_label.text() == title
        assert card.theme_color == color
        assert card.icon_label.pixmap() is not None
        assert card.arrow_label.pixmap() is not None

    # Test clicking a tool card (e.g. Edge Detection)
    edge_card = dash.tool_cards[5]
    assert edge_card.title_label.text() == "Edge Detection"
    dash.category_requested.emit(edge_card.category)

    # Should switch to toolkit workspace
    assert window.main_stack.currentWidget() == window.toolkit_widget


def test_search_and_profile_components(qapp):
    window = MainWindow()

    # Search bar exists
    assert window.search_input is not None
    assert window.search_input.placeholderText() == "Search features..."

    # Test typing query in search input
    window.search_input.setText("Sobel")
    # Verify no crash on text change or enter
    window.search_input.returnPressed.emit()

    # Profile button exists
    assert window.profile_btn is not None
    assert "DJ" in window.profile_btn.toolTip() or window.profile_btn.text().strip() == "▼"


def test_ui_icons_generation():
    # Aperture pixmap
    aperture = create_aperture_pixmap(36)
    assert not aperture.isNull()
    assert aperture.width() == 36

    # DJ avatar pixmap
    avatar = create_avatar_pixmap("DJ", 34)
    assert not avatar.isNull()
    assert avatar.width() == 34

    # Themed tool icons
    for key, color in [
        ("basic", "#2563eb"),
        ("intensity", "#ea580c"),
        ("enhancement", "#7c3aed"),
        ("histogram", "#059669"),
        ("spatial", "#e11d48"),
        ("edges", "#0891b2"),
    ]:
        icon_pixmap = create_theme_tool_icon(key, color, 48)
        assert not icon_pixmap.isNull()
        assert icon_pixmap.width() == 48
