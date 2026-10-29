"""DIP Studio — Digital Image Processing Laboratory.
Main window featuring full-width dark navy top navigation bar,
instant feature search popup, profile dropdown, and responsive desktop layout.
"""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QStatusBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .comparison_page import ComparisonPage
from .cropping_page import CroppingPage
from .dashboard import DashboardPage
from .dip_page import DipPage
from .experiments_page import ExperimentsPage
from .export_page import ExportPage
from .feature_registry import FEATURES
from .frequency_page import FrequencyPage
from .project_info_page import ProjectInfoPage
from .restoration_page import RestorationPage
from .state import ProjectState
from .ui_icons import (
    create_aperture_pixmap,
    create_avatar_pixmap,
    create_nav_icon,
    create_search_icon,
)

STYLE = """
/* Global typography and surfaces */
QMainWindow, QWidget {
    background: #f0f4f9;
    color: #1e293b;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    font-size: 13px;
}

/* Ensure labels inside cards have transparent background */
QFrame#heroCard QLabel,
QFrame#restorationPreviewCard QLabel,
QFrame#dashboardPreviewTile QLabel,
QFrame#toolCard QLabel,
QFrame#projectGoalBanner QLabel,
QFrame#topNavBar QLabel {
    background: transparent;
}

/* ========================================================
   TOP NAVIGATION BAR (Dark Navy Blue)
   ======================================================== */
QFrame#topNavBar {
    background-color: #0b132b;
    border-bottom: 1px solid #1c2b4e;
    min-height: 50px;
    max-height: 50px;
}

QFrame#topNavBar QWidget {
    background: transparent;
}

QLabel#brandTitle {
    color: #ffffff;
    font-size: 14.5px;
    font-weight: 800;
    letter-spacing: 0.2px;
}

QLabel#brandSubtitle {
    color: #818cf8;
    font-size: 9.5px;
    font-weight: 600;
    letter-spacing: 0.3px;
}

/* Navigation items */
QPushButton.navBtn {
    background: transparent;
    color: #94a3b8;
    border: 1px solid transparent;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 6px;
    outline: none;
    min-height: 28px;
}

QPushButton.navBtn:hover {
    background: #172554;
    color: #f8fafc;
}

QPushButton.navBtn[active="true"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #8b5cf6);
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.25);
    border-radius: 6px;
    font-weight: 700;
    padding: 4px 7px;
    min-height: 28px;
}

/* Search bar in nav */
QFrame#navSearchFrame {
    background: #131d38;
    border: 1px solid #223253;
    border-radius: 14px;
    max-height: 28px;
    min-height: 28px;
}

QFrame#navSearchFrame:focus-within {
    border: 1px solid #3b82f6;
    background: #162446;
}

QLineEdit#navSearchInput {
    background: transparent;
    border: none;
    color: #f8fafc;
    font-size: 11px;
    padding: 1px 3px;
}

QLineEdit#navSearchInput::placeholder {
    color: #64748b;
}

/* Profile button */
QPushButton#profileBtn {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 15px;
    padding: 1px 4px 1px 1px;
    color: #cbd5e1;
    font-size: 10px;
}

QPushButton#profileBtn:hover {
    background: #1a2744;
    border-color: #2e3e60;
}

/* ========================================================
   DASHBOARD & CARDS STYLING
   ======================================================== */
QScrollArea#dashboardScroll, QWidget#dashboardContent {
    background: #f0f4f9;
}

/* Welcome Hero Card */
QFrame#heroCard {
    background: qradialgradient(cx:0.9, cy:0.2, radius:1.2, fx:0.9, fy:0.2,
                                stop:0 #f5f3ff, stop:0.4 #f8faff, stop:1.0 #ffffff);
    border: 1px solid #e0e7ff;
    border-radius: 14px;
}

QLabel#welcomeBadge {
    background: #eef2ff;
    color: #4f46e5;
    border: 1px solid #c7d2fe;
    border-radius: 9px;
    font-size: 10px;
    font-weight: 700;
    padding: 2px 7px;
}

QLabel#heroSubtitle {
    color: #0f172a;
    font-size: 15px;
    font-weight: 750;
}

QLabel#heroDescription {
    color: #64748b;
    font-size: 11.5px;
    line-height: 1.35;
}

QPushButton#heroPrimaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #7c3aed);
    color: #ffffff;
    border: none;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 700;
    padding: 7px 15px;
}

QPushButton#heroPrimaryBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1d4ed8, stop:1 #6d28d9);
}

QPushButton#heroSecondaryBtn {
    background: #ffffff;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 650;
    padding: 7px 14px;
}

QPushButton#heroSecondaryBtn:hover {
    background: #f8fafc;
    border-color: #94a3b8;
}

/* Restoration Preview Card */
QFrame#restorationPreviewCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
}

QLabel#restorationPreviewTitle {
    color: #0f172a;
    font-size: 13.5px;
    font-weight: 750;
}

QPushButton#previewRefreshBtn {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 13px;
}

QPushButton#previewRefreshBtn:hover {
    background: #e2e8f0;
}

QFrame#dashboardPreviewTile {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 7px;
}

QLabel#dashboardPreviewTitle {
    color: #475569;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.2px;
}

QLabel#dashboardPreviewImage {
    background: #f1f5f9;
    border-radius: 5px;
    color: #94a3b8;
    font-size: 10px;
}

/* Explore DIP Tools Section */
QLabel#exploreSectionTitle {
    color: #0f172a;
    font-size: 16px;
    font-weight: 800;
}

QFrame#sectionUnderline {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #8b5cf6);
    border-radius: 2px;
}

/* Tool Cards */
QLabel#toolCardTitle {
    color: #0f172a;
    font-size: 12px;
    font-weight: 750;
}

QLabel#toolCardDescription {
    color: #64748b;
    font-size: 10.5px;
    line-height: 1.25;
}

/* Bottom goal banner */
QFrame#projectGoalBanner {
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 8px;
}

QLabel#goalText {
    color: #1e3a8a;
    font-size: 11px;
}

/* ========================================================
   TOOLKIT COLLAPSIBLE SIDEBAR & WORKSPACE
   ======================================================== */
QWidget#toolkitSidebar {
    background: #0f172a;
    border-right: 1px solid #1e293b;
}

QPushButton#backToDashBtn {
    background: #1e293b;
    color: #93c5fd;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 7px 11px;
    font-weight: 700;
    text-align: left;
}

QPushButton#backToDashBtn:hover {
    background: #2563eb;
    color: #ffffff;
    border-color: #3b82f6;
}

QTreeWidget#toolkitTree {
    background: #0f172a;
    border: none;
    color: #cbd5e1;
    font-size: 12px;
    outline: none;
}

QTreeWidget#toolkitTree::item {
    padding: 5px 7px;
    margin: 1px 0px;
    border-radius: 5px;
}

QTreeWidget#toolkitTree::item:hover {
    background: #1e293b;
    color: #ffffff;
}

QTreeWidget#toolkitTree::item:selected {
    background: #2563eb;
    color: #ffffff;
    font-weight: 600;
}

/* General standard controls */
QFrame#card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
}

QLabel#cardTitle {
    font-size: 14px;
    font-weight: 700;
    color: #0f172a;
    padding-bottom: 4px;
}

QLabel#pageTitle {
    font-size: 20px;
    font-weight: 750;
    color: #0f172a;
    padding: 4px 0 6px 0;
}

QLabel#muted {
    color: #64748b;
}

QPushButton {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    color: #1e293b;
    padding: 6px 12px;
    font-weight: 600;
}

QPushButton:hover {
    background: #f1f5f9;
}

QPushButton#primaryButton {
    background: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 7px;
    font-weight: 700;
    padding: 7px 13px;
}

QPushButton#primaryButton:hover {
    background: #1d4ed8;
}

QComboBox, QSpinBox, QDoubleSpinBox {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 5px 7px;
    color: #1e293b;
}

QTableWidget {
    background: #ffffff;
    alternate-background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    gridline-color: #e2e8f0;
}

QHeaderView::section {
    background: #f1f5f9;
    color: #1e293b;
    font-weight: 650;
    border: none;
    padding: 6px;
}

QStatusBar {
    background: #0b132b;
    color: #94a3b8;
    border-top: 1px solid #1c2b4e;
    font-size: 11px;
}

/* Floating Search Popup */
QMenu {
    background-color: #0f172a;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 4px;
    color: #f8fafc;
}

QMenu::item {
    padding: 5px 14px;
    border-radius: 4px;
}

QMenu::item:selected {
    background-color: #2563eb;
    color: #ffffff;
}

QMenu::separator {
    height: 1px;
    background: #1e293b;
    margin: 3px 6px;
}

/* Search shortcut badge */
QLabel#searchKbdBadge {
    background: #1e293b;
    color: #94a3b8;
    border: 1px solid #334155;
    border-radius: 4px;
    font-size: 9.5px;
    font-weight: 600;
    padding: 1px 5px;
}

/* ========================================================
   IMAGE RESTORATION PAGE STYLING
   ======================================================== */
QScrollArea#restorationScrollArea, QWidget#restorationContent {
    background: #f0f4f9;
}

/* Breadcrumbs */
QPushButton#breadcrumbLink {
    background: transparent;
    border: none;
    color: #2563eb;
    font-size: 11.5px;
    font-weight: 600;
    padding: 0;
    text-align: left;
}

QPushButton#breadcrumbLink:hover {
    color: #1d4ed8;
    text-decoration: underline;
}

QLabel#breadcrumbSep {
    color: #94a3b8;
    font-size: 12px;
}

QLabel#breadcrumbActive {
    color: #0f172a;
    font-size: 11.5px;
    font-weight: 600;
}

QLabel#pageSubtitle {
    color: #64748b;
    font-size: 12px;
    padding-bottom: 2px;
}

/* Settings Card */
QFrame#settingsCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

QFrame#settingsCard QLabel {
    background: transparent;
}

QLabel#settingsCardTitle {
    color: #0f172a;
    font-size: 13.5px;
    font-weight: 750;
}

QLabel#cardSubTitle {
    color: #64748b;
    font-size: 11px;
    background: transparent;
}

QLabel#subSectionHeading {
    color: #0f172a;
    font-size: 11.5px;
    font-weight: 700;
    background: transparent;
}

QFrame#restorationTheoryStrip {
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 6px;
}

QLabel#restorationTheoryText {
    color: #1e40af;
    font-size: 11px;
    line-height: 1.4;
    background: transparent;
}

/* Upload Drop Area */
QFrame#imageDropUploadArea {
    background: #f8fafc;
    border: 1.5px dashed #cbd5e1;
    border-radius: 8px;
}

QFrame#imageDropUploadArea:hover {
    border-color: #3b82f6;
    background: #eff6ff;
}

QFrame#imageDropUploadArea[dragActive="true"] {
    border-color: #2563eb;
    background: #dbeafe;
}

QFrame#imageDropUploadArea[loaded="true"] {
    border: 1px solid #e2e8f0;
    background: #f8fafc;
}

QLabel#dropAreaMainText {
    color: #0f172a;
    font-size: 12px;
    font-weight: 650;
    background: transparent;
}

QLabel#dropAreaSubText {
    color: #64748b;
    font-size: 10.5px;
    background: transparent;
}

QLabel#uploadThumb {
    background: #e2e8f0;
    border-radius: 6px;
}

QLabel#uploadFileName {
    color: #0f172a;
    font-size: 12px;
    font-weight: 700;
    background: transparent;
}

QLabel#uploadFileMeta {
    color: #64748b;
    font-size: 10.5px;
    background: transparent;
}

QPushButton#uploadChangeBtn {
    background: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 10px;
}

QPushButton#uploadChangeBtn:hover {
    background: #dbeafe;
}

QPushButton#uploadRemoveBtn {
    background: #ffffff;
    color: #ef4444;
    border: 1px solid #fecaca;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 10px;
}

QPushButton#uploadRemoveBtn:hover {
    background: #fef2f2;
}

/* Synchronized Parameters */
QLabel#paramLabelTitle {
    color: #334155;
    font-size: 11.5px;
    font-weight: 600;
    background: transparent;
}

QLabel#paramUnitBadge {
    color: #64748b;
    font-size: 10.5px;
    font-weight: 600;
    background: transparent;
}

QPushButton#nudgeBtn {
    background: #ffffff;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 14px;
    font-weight: 700;
    padding: 0px;
    margin: 0px;
    text-align: center;
}

QPushButton#nudgeBtn:hover {
    background: #f1f5f9;
    border-color: #94a3b8;
    color: #0f172a;
}

QDoubleSpinBox#paramSpinBox, QComboBox#kernelSelector {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    color: #0f172a;
    font-size: 11.5px;
    padding: 2px 6px;
}

QDoubleSpinBox#paramSpinBox:focus, QComboBox#kernelSelector:focus {
    border-color: #2563eb;
}

QSlider#paramSlider::groove:horizontal {
    height: 4px;
    background: #e2e8f0;
    border-radius: 2px;
}

QSlider#paramSlider::sub-page:horizontal {
    background: #2563eb;
    border-radius: 2px;
}

QSlider#paramSlider::handle:horizontal {
    background: #ffffff;
    border: 2px solid #2563eb;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}

QSlider#paramSlider::handle:horizontal:hover {
    background: #2563eb;
}

QPushButton#resetParamsBtn {
    background: #ffffff;
    color: #2563eb;
    border: 1px solid #bfdbfe;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 8px;
}

QPushButton#resetParamsBtn:hover {
    background: #eff6ff;
}

/* Preview Card & Metadata */
QFrame#previewCard, QFrame#restorationWorkflowCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

QFrame#previewCard QLabel, QFrame#restorationWorkflowCard QLabel {
    background: transparent;
}

QPushButton#resetViewsBtn {
    background: #ffffff;
    color: #475569;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 10px;
}

QPushButton#resetViewsBtn:hover {
    background: #f1f5f9;
    color: #0f172a;
}

QFrame#imageMetadataCard {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
}

QLabel#metaItemTitle {
    color: #64748b;
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    background: transparent;
}

QLabel#metaItemValue {
    color: #0f172a;
    font-size: 11.5px;
    font-weight: 700;
    background: transparent;
}

QLabel#formFieldLabel {
    color: #475569;
    font-size: 12px;
    font-weight: 600;
}

/* Info strip */
QFrame#infoStrip {
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 6px;
}

QLabel#infoStripText {
    color: #1e40af;
    font-size: 11px;
    line-height: 1.35;
    background: transparent;
}

/* Status strip */
QFrame#statusStrip {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
}

QLabel#statusStripText {
    color: #334155;
    font-size: 11.5px;
    font-weight: 550;
    background: transparent;
}

QProgressBar#restoreProgressBar {
    background: #e2e8f0;
    border-radius: 4px;
    text-align: center;
    font-size: 9.5px;
    color: #475569;
}

QProgressBar#restoreProgressBar::chunk {
    background: #2563eb;
    border-radius: 4px;
}

QPushButton#cancelBtn {
    background: #fee2e2;
    color: #b91c1c;
    border: 1px solid #fca5a5;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
}

QPushButton#cancelBtn:hover {
    background: #fecaca;
}

/* Action buttons */
QPushButton#primaryActionButton {
    background: #2563eb;
    color: #ffffff;
    border: 1px solid #2563eb;
    border-radius: 7px;
    font-size: 12.5px;
    font-weight: 650;
    padding: 6px 14px;
}

QPushButton#primaryActionButton:hover {
    background: #1d4ed8;
    border-color: #1d4ed8;
}

QPushButton#primaryActionButton:disabled {
    background: #93c5fd;
    border-color: #93c5fd;
    color: #f8fafc;
}

QPushButton#secondaryActionButton {
    background: #ffffff;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    font-size: 12.5px;
    font-weight: 650;
    padding: 6px 14px;
}

QPushButton#secondaryActionButton:hover {
    background: #f8fafc;
    border-color: #94a3b8;
}

QPushButton#secondaryActionButton:disabled {
    background: #f1f5f9;
    color: #94a3b8;
    border-color: #e2e8f0;
}

QPushButton#chooseImageBtn {
    background: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 12px;
}

QPushButton#chooseImageBtn:hover {
    background: #dbeafe;
}

QPushButton#clearBtn {
    background: #ffffff;
    color: #64748b;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 12px;
}

QPushButton#clearBtn:hover {
    background: #f8fafc;
    color: #ef4444;
    border-color: #fca5a5;
}

/* Result Cards */
QFrame#restorationResultCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}

QFrame#restorationResultCard QLabel {
    background: transparent;
}

QLabel#resultCardHeading {
    color: #0f172a;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.1px;
}

QFrame#cardSeparator {
    background: #e2e8f0;
    max-height: 1px;
}

QFrame#placeholderBox {
    background: #f8fafc;
    border: 1.5px dashed #cbd5e1;
    border-radius: 6px;
}

QLabel#placeholderMainText {
    color: #475569;
    font-size: 12px;
    font-weight: 650;
}

QLabel#placeholderHelperText {
    color: #94a3b8;
    font-size: 11px;
    line-height: 1.3;
}

/* Active Result Viewport */
QScrollArea#resultViewport {
    background: #f8fafc;
    border-radius: 6px;
}

QScrollArea#resultViewport QWidget {
    background: transparent;
}

QWidget#resultToolbar QPushButton {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    color: #334155;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 7px;
}

QWidget#resultToolbar QPushButton:hover {
    background: #f1f5f9;
    border-color: #94a3b8;
}

/* ========================================================
   RESTORATION COMPARISON PAGE STYLING
   ======================================================== */
QScrollArea#comparisonScrollArea, QWidget#comparisonContent {
    background: #f0f4f9;
}

QPushButton#exportComparisonBtn {
    background: #ffffff;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 650;
    padding: 6px 14px;
}

QPushButton#exportComparisonBtn:hover {
    background: #f8fafc;
    border-color: #94a3b8;
    color: #2563eb;
}

/* Comparison Settings Card */
QFrame#comparisonSettingsCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

QFrame#comparisonSettingsCard QLabel {
    background: transparent;
}

/* Test Image Pill */
QFrame#testImagePill {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 7px;
}

QFrame#testImagePill QLabel {
    background: transparent;
}

QLabel#pillName {
    color: #0f172a;
    font-size: 11px;
    font-weight: 700;
}

QLabel#pillMeta {
    color: #64748b;
    font-size: 10px;
}

QPushButton#pillChangeBtn {
    background: #eff6ff;
    color: #2563eb;
    border: 1px solid #bfdbfe;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 600;
    padding: 3px 8px;
}

QPushButton#pillChangeBtn:hover {
    background: #dbeafe;
}

QLabel#compactFieldLabel {
    color: #475569;
    font-size: 11px;
    font-weight: 600;
}

QSpinBox#compactInput, QDoubleSpinBox#compactInput, QComboBox#compactInput {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 2px 6px;
    color: #1e293b;
    font-size: 11.5px;
}

QPushButton#runComparisonBtn {
    background: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    font-size: 11.5px;
    font-weight: 700;
    padding: 5px 14px;
}

QPushButton#runComparisonBtn:hover {
    background: #1d4ed8;
}

/* 5-Card Image Comparison Gallery */
QFrame#comparisonGalleryCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}

QFrame#comparisonGalleryCard QLabel {
    background: transparent;
}

QLabel#galleryCardTitle {
    color: #0f172a;
    font-size: 11.5px;
    font-weight: 700;
}

QPushButton#expandBtn {
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    color: #64748b;
    font-size: 11px;
    padding: 0;
}

QPushButton#expandBtn:hover {
    background: #e2e8f0;
    color: #0f172a;
}

/* Bottom Panels (Table & Chart Cards) */
QFrame#comparisonCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

QFrame#comparisonCard QLabel {
    background: transparent;
}

QLabel#sectionCardTitle {
    color: #0f172a;
    font-size: 13.5px;
    font-weight: 750;
}

/* Table Widget */
QTableWidget#metricsTable {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    gridline-color: #f1f5f9;
}

QTableWidget#metricsTable QHeaderView::section {
    background: #f8fafc;
    color: #475569;
    font-size: 11px;
    font-weight: 700;
    border: none;
    border-bottom: 1px solid #e2e8f0;
    padding: 6px 8px;
}

QTableWidget#metricsTable::item {
    padding: 4px 8px;
    border-bottom: 1px solid #f8fafc;
    font-size: 11.5px;
    color: #1e293b;
}

/* ========================================================
   FREQUENCY ANALYSIS PAGE STYLING
   ======================================================== */
QScrollArea#frequencyScrollArea, QWidget#frequencyContent {
    background: #f0f4f9;
}

QPushButton#theoryActionBtn {
    background: #ffffff;
    color: #1e40af;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 650;
    padding: 6px 14px;
}

QPushButton#theoryActionBtn:hover {
    background: #eff6ff;
    border-color: #93c5fd;
    color: #1d4ed8;
}

QFrame#analysisOptionsCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

QFrame#analysisOptionsCard QLabel {
    background: transparent;
}

QFrame#mathModelCard, QFrame#observationsCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

QFrame#mathModelCard QLabel, QFrame#observationsCard QLabel {
    background: transparent;
}

QFrame#mathEquationBox {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 3px solid #2563eb;
    border-radius: 4px;
}

QProgressBar#analysisProgressBar {
    background: #e2e8f0;
    border-radius: 2px;
}

QProgressBar#analysisProgressBar::chunk {
    background: #2563eb;
    border-radius: 2px;
}

QFrame#experimentSettingsCard, QFrame#resultsTableCard, QFrame#performanceAnalysisCard {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

QFrame#experimentSettingsCard QLabel, QFrame#resultsTableCard QLabel, QFrame#performanceAnalysisCard QLabel {
    background: transparent;
}

QLineEdit#tableSearchInput {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 11.5px;
    color: #0f172a;
}

QLineEdit#tableSearchInput:focus {
    border-color: #2563eb;
    background: #ffffff;
}

QPushButton#runExperimentBtn {
    background-color: #2563eb;
    color: #ffffff;
    border: 1px solid #2563eb;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    padding: 7px 16px;
}

QPushButton#runExperimentBtn:hover {
    background-color: #1d4ed8;
    border-color: #1d4ed8;
}

QPushButton#runExperimentBtn:disabled {
    background-color: #94a3b8;
    border-color: #94a3b8;
    color: #f1f5f9;
}

QPushButton#cancelExperimentBtn {
    background-color: #ffffff;
    color: #dc2626;
    border: 1px solid #fca5a5;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    padding: 7px 14px;
}

QPushButton#cancelExperimentBtn:hover {
    background-color: #fef2f2;
    border-color: #ef4444;
}

QPushButton#cancelExperimentBtn:disabled {
    color: #cbd5e1;
    border-color: #e2e8f0;
    background-color: #ffffff;
}

QPushButton#saveGraphBtn {
    background-color: #ffffff;
    color: #2563eb;
    border: 1px solid #bfdbfe;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    padding: 7px 14px;
}

QPushButton#saveGraphBtn:hover {
    background-color: #eff6ff;
    border-color: #2563eb;
}

QPushButton#saveGraphBtn:disabled {
    color: #94a3b8;
    border-color: #e2e8f0;
    background-color: #ffffff;
}

QProgressBar#experimentsProgressBar {
    background: #e2e8f0;
    border-radius: 2px;
}

QProgressBar#experimentsProgressBar::chunk {
    background: #2563eb;
    border-radius: 2px;
}

QTableWidget#experimentsMetricsTable {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    gridline-color: #f1f5f9;
    font-size: 11.5px;
    color: #1e293b;
    selection-background-color: #e0f2fe;
    selection-color: #0f172a;
}

QTableWidget#experimentsMetricsTable::item {
    padding: 6px 10px;
    border-bottom: 1px solid #f1f5f9;
}

QTableWidget#experimentsMetricsTable::item:selected {
    background-color: #e0f2fe;
}
"""


class MainWindow(QMainWindow):
    """Main desktop application window with full-width dark navy top navigation."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("DIP Studio — Digital Image Processing Laboratory")
        self.resize(1440, 900)
        self.setMinimumSize(1000, 680)
        self.setStyleSheet(STYLE)
        self.state = ProjectState()

        # Central widget container
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Top Navigation Bar (Full width Dark Navy)
        self.nav_bar = self._build_top_nav_bar()
        root_layout.addWidget(self.nav_bar)

        # 2. Main Workspace (Stacked widgets)
        self.main_stack = QStackedWidget()
        root_layout.addWidget(self.main_stack, 1)

        # 3. Instantiate pages
        self.pages: dict[str, int] = {}
        self.nav_buttons: dict[str, QPushButton] = {}

        # Instantiate core pages
        self.dashboard_page = DashboardPage(self.state)
        self.restoration_page = RestorationPage(self.state)
        self.comparison_page = ComparisonPage(self.state)
        self.frequency_page = FrequencyPage(self.state)
        self.experiments_page = ExperimentsPage(self.state)
        self.export_page = ExportPage(self.state)
        self.project_info_page = ProjectInfoPage()

        # Register core pages in main stack
        core_pages_spec = [
            ("Dashboard", "dashboard", self.dashboard_page),
            ("Gaussian Blur Restoration", "restoration", self.restoration_page),
            ("Restoration Comparison", "comparison", self.comparison_page),
            ("Frequency Analysis", "frequency", self.frequency_page),
            ("Experiments & Results", "experiments", self.experiments_page),
            ("Export Results", "export", self.export_page),
            ("Project Information", "info", self.project_info_page),
        ]

        for title, key, page_widget in core_pages_spec:
            idx = self.main_stack.addWidget(page_widget)
            self.pages[key] = idx

        # 4. Instantiate Toolkit Workspace (Collapsible sidebar + DIP Tool Stack)
        self.toolkit_widget, self.toolkit_stack, self.toolkit_tree, self.feature_page_map = (
            self._build_toolkit_workspace()
        )
        self.toolkit_page_index = self.main_stack.addWidget(self.toolkit_widget)

        # 5. Connect navigation actions
        self._wire_navigation_buttons()

        # Connect Dashboard actions
        self.dashboard_page.start_requested.connect(
            lambda: self.switch_to_page("restoration")
        )
        self.dashboard_page.documentation_requested.connect(
            lambda: self.switch_to_page("info")
        )
        self.dashboard_page.category_requested.connect(self.open_category)

        # Connect Restoration page breadcrumb back to Dashboard
        self.restoration_page.back_to_dashboard.connect(
            lambda: self.switch_to_page("dashboard")
        )

        # Connect Restoration Comparison page breadcrumbs
        self.comparison_page.navigate_dashboard.connect(
            lambda: self.switch_to_page("dashboard")
        )
        self.comparison_page.navigate_restoration.connect(
            lambda: self.switch_to_page("restoration")
        )

        # Connect Frequency Analysis page breadcrumbs
        self.frequency_page.navigate_dashboard.connect(
            lambda: self.switch_to_page("dashboard")
        )

        # Connect Experiments & Results page breadcrumbs
        self.experiments_page.navigate_dashboard.connect(
            lambda: self.switch_to_page("dashboard")
        )

        # Global Ctrl + K search shortcut
        self.search_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        self.search_shortcut.activated.connect(self._focus_search)

        # Status Bar
        status = QStatusBar()
        self.setStatusBar(status)
        self.state.message.connect(lambda msg: status.showMessage(msg, 5000))
        status.showMessage("Ready · DIP Studio Laboratory Initialized")

        # Set default active page: Dashboard
        self.switch_to_page("dashboard")

    def _focus_search(self):
        """Quickly focus and select search input on Ctrl+K."""
        self.search_input.setFocus()
        self.search_input.selectAll()


    def _build_top_nav_bar(self) -> QFrame:
        """Create the full-width dark navy top navigation bar."""
        bar = QFrame()
        bar.setObjectName("topNavBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(6)

        # Left: Brand (Aperture logo + Title)
        brand_widget = QWidget()
        brand_layout = QHBoxLayout(brand_widget)
        brand_layout.setContentsMargins(0, 0, 0, 0)
        brand_layout.setSpacing(6)

        logo_label = QLabel()
        logo_label.setFixedSize(24, 24)
        logo_label.setPixmap(create_aperture_pixmap(24))
        brand_layout.addWidget(logo_label)

        title_container = QVBoxLayout()
        title_container.setSpacing(0)
        title_container.setAlignment(Qt.AlignVCenter)

        brand_title = QLabel("DIP Studio")
        brand_title.setObjectName("brandTitle")
        title_container.addWidget(brand_title)

        brand_sub = QLabel("Image Laboratory")
        brand_sub.setObjectName("brandSubtitle")
        title_container.addWidget(brand_sub)

        brand_layout.addLayout(title_container)
        layout.addWidget(brand_widget)

        layout.addSpacing(4)

        # Center: Horizontal Navigation Buttons
        self.nav_button_container = QHBoxLayout()
        self.nav_button_container.setSpacing(1)
        layout.addLayout(self.nav_button_container)

        layout.addStretch(1)

        # Right: Search Bar
        search_frame = QFrame()
        search_frame.setObjectName("navSearchFrame")
        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(6, 0, 6, 0)
        search_layout.setSpacing(3)

        search_icon = QLabel()
        search_icon.setFixedSize(13, 13)
        search_icon.setPixmap(create_search_icon("#94a3b8", 13))
        search_layout.addWidget(search_icon)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("navSearchInput")
        self.search_input.setPlaceholderText("Search features...")
        self.search_input.setFixedWidth(118)
        self.search_input.textChanged.connect(self._on_search_query_changed)
        self.search_input.returnPressed.connect(self._on_search_enter_pressed)
        search_layout.addWidget(self.search_input)

        kbd_badge = QLabel("Ctrl + K")
        kbd_badge.setObjectName("searchKbdBadge")
        search_layout.addWidget(kbd_badge)

        layout.addWidget(search_frame)

        layout.addSpacing(2)

        # Right: User Profile Avatar & Dropdown Menu
        self.profile_btn = QPushButton()
        self.profile_btn.setObjectName("profileBtn")
        self.profile_btn.setCursor(Qt.PointingHandCursor)
        self.profile_btn.setIcon(QIcon(create_avatar_pixmap("DJ", 26)))
        self.profile_btn.setIconSize(QSize(26, 26))
        self.profile_btn.setText(" ▼")
        self.profile_btn.clicked.connect(self._show_profile_menu)
        layout.addWidget(self.profile_btn)

        return bar

    def _wire_navigation_buttons(self):
        """Build and wire the 7 horizontal navigation buttons in the top bar."""
        nav_items = [
            ("dashboard", "Dashboard", "dashboard"),
            ("restoration", "Image Restoration", "restoration"),
            ("comparison", "Comparison", "comparison"),
            ("frequency", "Frequency Analysis", "frequency"),
            ("experiments", "Experiments & Results", "experiments"),
            ("export", "Export Results", "export"),
            ("info", "Project Information", "info"),
        ]

        for key, label, icon_name in nav_items:
            btn = QPushButton(f" {label}")
            btn.setProperty("class", "navBtn")
            btn.setObjectName(f"nav_{key}")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setIcon(create_nav_icon(icon_name, "#94a3b8", 13))
            btn.setIconSize(QSize(13, 13))
            btn.setProperty("active", "false")
            btn.clicked.connect(lambda checked=False, k=key: self.switch_to_page(k))
            self.nav_button_container.addWidget(btn)
            self.nav_buttons[key] = btn

    def _build_toolkit_workspace(self):
        """Build the workspace for traditional DIP features with collapsible navigator."""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Left toolkit sidebar
        sidebar = QWidget()
        sidebar.setObjectName("toolkitSidebar")
        sidebar.setFixedWidth(270)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(10, 12, 10, 10)
        side_layout.setSpacing(8)

        # Back to Dashboard button
        back_btn = QPushButton("◀  Back to Dashboard")
        back_btn.setObjectName("backToDashBtn")
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.clicked.connect(lambda: self.switch_to_page("dashboard"))
        side_layout.addWidget(back_btn)

        # Section header
        toolkit_header = QLabel("DIP Operations Catalog")
        toolkit_header.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: 700; padding: 4px 4px;")
        side_layout.addWidget(toolkit_header)

        # Tree of all DIP categories and features
        tree = QTreeWidget()
        tree.setObjectName("toolkitTree")
        tree.setHeaderHidden(True)
        tree.setIndentation(12)
        tree.setUniformRowHeights(True)

        side_layout.addWidget(tree, 1)

        # Version label
        ver = QLabel("Traditional DIP · Extensible Toolkit")
        ver.setStyleSheet("color: #64748b; font-size: 10.5px; padding: 4px;")
        side_layout.addWidget(ver)

        layout.addWidget(sidebar)

        # Right: Toolkit stacked widget for feature pages
        toolkit_stack = QStackedWidget()
        layout.addWidget(toolkit_stack, 1)

        feature_page_map = {}
        category_nodes = {}

        for feature in FEATURES:
            parent = category_nodes.get(feature.category)
            if parent is None:
                parent = QTreeWidgetItem([feature.category])
                parent.setExpanded(False)
                tree.addTopLevelItem(parent)
                category_nodes[feature.category] = parent

            child = QTreeWidgetItem([feature.title])
            parent.addChild(child)

            # Build page
            if feature.title == "Image Cropping and ROI":
                page = CroppingPage(feature)
            else:
                page = DipPage(feature)

            idx = toolkit_stack.addWidget(page)
            feature_page_map[feature.title] = (idx, child)

        tree.itemClicked.connect(self._on_toolkit_tree_clicked)

        return container, toolkit_stack, tree, feature_page_map

    def switch_to_page(self, key: str):
        """Switch to one of the 7 core pages and update active navigation styling."""
        if key in self.pages:
            self.main_stack.setCurrentIndex(self.pages[key])

            # Update active navigation button properties
            for nav_key, btn in self.nav_buttons.items():
                is_active = (nav_key == key)
                btn.setProperty("active", "true" if is_active else "false")
                # Reload style
                btn.style().unpolish(btn)
                btn.style().polish(btn)
                # Update icon color
                btn.setIcon(create_nav_icon(nav_key, "#ffffff" if is_active else "#94a3b8", 13))

    def open_feature(self, feature_title: str):
        """Navigate to a specific granular DIP toolkit feature."""
        if feature_title not in self.feature_page_map:
            return

        idx, item = self.feature_page_map[feature_title]
        self.toolkit_stack.setCurrentIndex(idx)
        self.toolkit_tree.setCurrentItem(item)
        if item.parent():
            item.parent().setExpanded(True)

        # Switch main stack to the toolkit workspace
        self.main_stack.setCurrentIndex(self.toolkit_page_index)

        # Clear top nav active highlight (since we are in a sub-tool)
        for nav_key, btn in self.nav_buttons.items():
            btn.setProperty("active", "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.setIcon(create_nav_icon(nav_key, "#94a3b8", 13))

        self.statusBar().showMessage(f"Opened tool: {feature_title}", 4000)

    def open_category(self, category_name: str):
        """When a user clicks one of the 6 tool cards on Dashboard, open that category."""
        # Find the first feature belonging to this category
        for feature in FEATURES:
            if feature.category == category_name:
                self.open_feature(feature.title)
                return

    def _on_toolkit_tree_clicked(self, item: QTreeWidgetItem, column: int = 0):
        """Handle clicks on the toolkit sidebar tree."""
        if item.childCount() > 0:
            item.setExpanded(not item.isExpanded())
            return

        title = item.text(0)
        if title in self.feature_page_map:
            idx, _ = self.feature_page_map[title]
            self.toolkit_stack.setCurrentIndex(idx)
            self.statusBar().showMessage(f"Active workspace: {title}", 3000)

    def _on_search_query_changed(self, text: str):
        """Interactive search filter matching features and core pages."""
        query = text.strip().casefold()
        if not query:
            return

        # Build matches list
        matches = []
        for nav_key, title, _ in [
            ("dashboard", "Dashboard", "dashboard"),
            ("restoration", "Gaussian Blur Restoration", "restoration"),
            ("comparison", "Restoration Comparison", "comparison"),
            ("frequency", "Frequency Analysis", "frequency"),
            ("experiments", "Experiments & Results", "experiments"),
            ("export", "Export Results", "export"),
            ("info", "Project Information & Documentation", "info"),
        ]:
            if query in title.casefold():
                matches.append(("core", nav_key, title))

        for feature in FEATURES:
            if query in feature.title.casefold() or query in feature.category.casefold():
                matches.append(("feature", feature.title, f"{feature.title}  ·  ({feature.category})"))

        if matches and self.search_input.hasFocus():
            self._show_search_popup(matches[:8])

    def _show_search_popup(self, matches: list[tuple[str, str, str]]):
        """Display an instant floating search results menu directly below the search input."""
        menu = QMenu(self)
        menu.setObjectName("searchMenu")

        for kind, target, display_text in matches:
            action = QAction(display_text, menu)
            if kind == "core":
                action.triggered.connect(lambda checked=False, k=target: self._navigate_from_search(k, True))
            else:
                action.triggered.connect(lambda checked=False, t=target: self._navigate_from_search(t, False))
            menu.addAction(action)

        pos = self.search_input.mapToGlobal(QPoint(0, self.search_input.height() + 4))
        menu.popup(pos)

    def _navigate_from_search(self, target: str, is_core: bool):
        self.search_input.clear()
        if is_core:
            self.switch_to_page(target)
        else:
            self.open_feature(target)

    def _on_search_enter_pressed(self):
        query = self.search_input.text().strip().casefold()
        if not query:
            return

        # Check core pages
        for nav_key, title in [
            ("dashboard", "Dashboard"),
            ("restoration", "Gaussian Blur Restoration"),
            ("comparison", "Restoration Comparison"),
            ("frequency", "Frequency Analysis"),
            ("experiments", "Experiments & Results"),
            ("export", "Export Results"),
            ("info", "Project Information"),
        ]:
            if query in title.casefold():
                self._navigate_from_search(nav_key, True)
                return

        # Check feature pages
        for feature in FEATURES:
            if query in feature.title.casefold():
                self._navigate_from_search(feature.title, False)
                return

    def _show_profile_menu(self):
        """Display user profile menu with project author information and actions."""
        menu = QMenu(self)
        menu.setObjectName("profileMenu")

        # Author header
        header_action = QAction("👤  Dipesh Jain (Author / Student)", menu)
        header_action.setEnabled(False)
        menu.addAction(header_action)

        info_action = QAction("🎓  DIP Studio — Digital Image Processing Lab", menu)
        info_action.setEnabled(False)
        menu.addAction(info_action)

        menu.addSeparator()

        doc_action = QAction("📑  Project Information & Documentation", menu)
        doc_action.triggered.connect(lambda: self.switch_to_page("info"))
        menu.addAction(doc_action)

        restore_action = QAction("🔬  Open Gaussian Blur Restoration", menu)
        restore_action.triggered.connect(lambda: self.switch_to_page("restoration"))
        menu.addAction(restore_action)

        reset_action = QAction("🔄  Reset Project State", menu)
        reset_action.triggered.connect(self._reset_project_state)
        menu.addAction(reset_action)

        menu.addSeparator()

        exit_action = QAction("❌  Exit Application", menu)
        exit_action.triggered.connect(self.close)
        menu.addAction(exit_action)

        pos = self.profile_btn.mapToGlobal(QPoint(0, self.profile_btn.height() + 4))
        menu.exec(pos)

    def _reset_project_state(self):
        """Reset the shared project state to initial state."""
        self.state.reset()
        self.dashboard_page.refresh()
        self.statusBar().showMessage("Project state and image cache reset to initial state.", 4000)

    def closeEvent(self, event):
        """Ensure all running background worker threads are safely cancelled before exit."""
        pages = [
            getattr(self, "comparison_page", None),
            getattr(self, "restoration_page", None),
            getattr(self, "frequency_page", None),
            getattr(self, "experiments_page", None),
        ]
        for page in pages:
            if page is not None and hasattr(page, "controller") and page.controller.busy:
                try:
                    page.controller.cancel()
                except Exception:
                    pass
        event.accept()
