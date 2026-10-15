from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow, QStackedWidget, QStatusBar, QVBoxLayout, QWidget, QTreeWidget, QTreeWidgetItem, QLineEdit, QScrollArea

from .comparison_page import ComparisonPage
from .dashboard import DashboardPage
from .experiments_page import ExperimentsPage
from .export_page import ExportPage
from .frequency_page import FrequencyPage
from .project_info_page import ProjectInfoPage
from .restoration_page import RestorationPage
from .state import ProjectState
from .feature_registry import FEATURES
from .cropping_page import CroppingPage
from .dip_page import DipPage


STYLE = """
QMainWindow, QWidget { background: #ffffff; color: #1f2937; font-family: 'Segoe UI'; font-size: 14px; }
QListWidget { background: #f3f4f6; border: none; padding: 14px 8px; outline: 0; }
QListWidget::item { padding: 14px 12px; margin: 3px; border-radius: 7px; color: #4b5563; }
QListWidget::item:selected { background: #2563eb; color: white; }
QFrame#card { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; }
QLabel#cardTitle { font-size: 16px; font-weight: 700; color: #111827; padding-bottom: 4px; }
QLabel#pageTitle { font-size: 26px; font-weight: 750; color: #111827; padding: 8px 0; }
QLabel#heroTitle { font-size: 38px; font-weight: 800; color: #111827; }
QLabel#heroSubtitle { color: #2563eb; font-weight: 700; letter-spacing: 1px; }
QLabel#flowLabel, QLabel#analysisBox { background: #f9fafb; border: 1px solid #e5e7eb; padding: 18px; border-radius: 9px; color: #374151; }
QLabel#muted { color: #6b7280; }
QLabel#imagePanel { background: #f9fafb; border: 1px dashed #9ca3af; border-radius: 8px; color: #6b7280; }
QPushButton { background: #f3f4f6; border: 1px solid #d1d5db; padding: 9px 14px; border-radius: 7px; color: #1f2937; }
QWidget#imageToolbar QPushButton { padding: 7px 6px; min-width: 36px; }
QPushButton:hover { background: #e5e7eb; }
QPushButton#primaryButton { background: #2563eb; border: none; font-weight: 700; padding: 13px; }
QPushButton#primaryButton:hover { background: #3b82f6; }
QComboBox, QDoubleSpinBox { background: #ffffff; border: 1px solid #d1d5db; border-radius: 6px; padding: 7px; color: #1f2937; }
QTableWidget { background: #ffffff; alternate-background-color: #f9fafb; border: 1px solid #e5e7eb; gridline-color: #e5e7eb; }
QHeaderView::section { background: #f3f4f6; color: #1f2937; border: none; padding: 8px; }
QScrollArea, QWidget#comparisonContent { background: #ffffff; }
QScrollArea#dashboardScroll, QWidget#dashboardContent { background: #f8fafc; }
QStatusBar { background: #f3f4f6; color: #4b5563; }
QTreeWidget { background: #10213b; border: none; padding: 8px; outline: 0; color: #dbe6f4; }
QTreeWidget::item { padding: 7px 6px; border-radius: 5px; }
QTreeWidget::item:selected { background: #2563eb; color: white; }
QTreeWidget::item:hover { background: #1b3458; }
QLineEdit { padding: 9px; border: 1px solid #334155; border-radius: 7px; background: #18253d; color: white; }
QLabel#dashboardTitle { color: #102447; font-family: Georgia; font-size: 48px; font-weight: 800; }
QLabel#dashboardSubtitle { color: #102447; font-family: Georgia; font-size: 25px; font-weight: 700; }
QLabel#dashboardDescription { color: #60789c; font-size: 15px; line-height: 1.45; }
QLabel#dashboardSectionTitle { color: #102447; font-family: Georgia; font-size: 23px; font-weight: 750; padding-bottom: 5px; border-bottom: 3px solid #1264f5; }
QPushButton#secondaryButton { background: #ffffff; border: 1px solid #c9d8ef; color: #174b9c; font-weight: 650; padding: 12px 15px; }
QPushButton#secondaryButton:hover { background: #eef5ff; }
QFrame#restorationPreview { background: #ffffff; border: 1px solid #cfe0f7; border-radius: 12px; }
QLabel#restorationPreviewTitle { color: #123c78; font-size: 16px; font-weight: 750; }
QFrame#dashboardPreviewTile { background: #f7fbff; border: 1px solid #dbe8f8; border-radius: 8px; }
QLabel#dashboardPreviewTitle { color: #36506f; font-size: 11px; font-weight: 700; }
QLabel#dashboardPreviewImage { background: #edf4fc; color: #64748b; border-radius: 5px; font-size: 11px; }
QFrame#toolCard { background: #ffffff; border: 1px solid #dce8f8; border-radius: 11px; }
QFrame#toolCard:hover { background: #f6faff; border-color: #87afe8; }
QLabel#toolThumbnail { background: #edf4fc; border-radius: 7px; }
QLabel#toolCardTitle { color: #102447; font-family: Georgia; font-size: 16px; font-weight: 700; }
QLabel#toolCardDescription { color: #60789c; font-size: 13px; }
QLabel#toolCardArrow { background: #e4f0ff; border-radius: 18px; color: #1264f5; font-size: 28px; font-weight: 700; }
QFrame#projectGoal { background: #eaf4ff; border: 1px solid #c5defa; border-radius: 10px; }
QLabel#goalText { color: #24466d; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("DIP Studio — Digital Image Processing Laboratory")
        self.resize(1440, 900); self.setMinimumSize(1000, 680); self.setStyleSheet(STYLE)
        self.state = ProjectState()
        central = QWidget(); self.setCentralWidget(central); root = QHBoxLayout(central); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        sidebar = QWidget(); sidebar.setStyleSheet("background:#10213b"); sidebar.setFixedWidth(300); side = QVBoxLayout(sidebar); side.setContentsMargins(12,16,12,12); side.setSpacing(8)
        brand = QLabel("◉  DIP STUDIO\n    IMAGE LABORATORY"); brand.setStyleSheet("font-size:17px;font-weight:800;color:white;padding:12px"); side.addWidget(brand)
        self.search=QLineEdit(); self.search.setPlaceholderText("Search features…"); side.addWidget(self.search)
        self.nav=QTreeWidget(); self.nav.setHeaderHidden(True); self.nav.setIndentation(14); self.nav.setUniformRowHeights(True)
        self.stack = QStackedWidget(); self.pages={}; self.category_items={}; self.core_items={}
        core=self.nav.invisibleRootItem()
        dashboard = DashboardPage(self.state)
        for title, page in (("Dashboard",dashboard),("Gaussian Blur Restoration",RestorationPage(self.state)),("Restoration Comparison",ComparisonPage(self.state)),("Frequency Analysis",FrequencyPage(self.state)),("Experiments & Results",ExperimentsPage(self.state)),("Export Results",ExportPage(self.state)),("Project Information",ProjectInfoPage())):
            item=QTreeWidgetItem([title]); core.addChild(item); self.pages[id(item)]=self.stack.addWidget(page); self.core_items[title]=item
        categories={}
        for feature in FEATURES:
            parent=categories.get(feature.category)
            if parent is None: parent=QTreeWidgetItem([feature.category]); core.addChild(parent); parent.setExpanded(False); categories[feature.category]=parent; self.category_items[feature.category]=parent
            item=QTreeWidgetItem([feature.title]); parent.addChild(item)
            page = CroppingPage(feature) if feature.title == "Image Cropping and ROI" else DipPage(feature)
            self.pages[id(item)]=self.stack.addWidget(page)
        self.nav.expandItem(core.child(0)); side.addWidget(self.nav,1); version=QLabel("Traditional DIP · extensible toolkit"); version.setStyleSheet("color:#91a0b8;padding:8px"); side.addWidget(version); root.addWidget(sidebar)
        root.addWidget(self.stack,1)
        self.nav.itemClicked.connect(self.open_item); self.search.textChanged.connect(self.filter_features)
        self.nav.setCurrentItem(self.core_items["Dashboard"]); self.stack.setCurrentIndex(self.pages[id(self.core_items["Dashboard"])])
        dashboard.start_requested.connect(lambda:self.open_item(self.core_items["Gaussian Blur Restoration"]))
        dashboard.documentation_requested.connect(lambda:self.open_item(self.core_items["Project Information"]))
        dashboard.category_requested.connect(self.open_category)
        status=QStatusBar(); self.setStatusBar(status); self.state.message.connect(lambda message:status.showMessage(message,5000)); status.showMessage("Ready")

    def open_item(self,item,column=0):
        page=self.pages.get(id(item))
        if page is not None: self.stack.setCurrentIndex(page)

    def filter_features(self,text):
        query=text.strip().casefold()
        for i in range(self.nav.topLevelItemCount()):
            parent=self.nav.topLevelItem(i); visible=query in parent.text(0).casefold(); child_visible=False
            for j in range(parent.childCount()):
                child=parent.child(j); match=query in child.text(0).casefold(); child.setHidden(bool(query) and not match); child_visible|=match
            parent.setHidden(bool(query) and not (visible or child_visible))
            if query and child_visible: parent.setExpanded(True)

    def open_category(self, category: str):
        """Open the first real workspace in a dashboard category card."""
        parent = self.category_items.get(category)
        if parent is None or parent.childCount() == 0:
            return
        parent.setExpanded(True)
        child = parent.child(0)
        self.nav.setCurrentItem(child)
        self.open_item(child)
