"""Compact multi-select dropdown widget for DIP Studio Experiments."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class MultiSelectDropdown(QWidget):
    """Compact multi-select dropdown with checkbox items and summary badge."""

    selectionChanged = Signal(list)

    def __init__(
        self,
        title: str,
        options: list[float | int | str],
        default_selected: list[float | int | str] | None = None,
        prefix: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.title = title
        self.prefix = prefix
        self.options = options
        self._checkboxes: dict[str, QCheckBox] = {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Trigger button
        self.btn = QPushButton()
        self.btn.setObjectName("multiSelectBtn")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.clicked.connect(self.toggle_popup)
        layout.addWidget(self.btn)

        # Popup frame
        self.popup = QFrame(self, Qt.Popup)
        self.popup.setObjectName("multiSelectPopup")
        self.popup.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.popup.setAttribute(Qt.WA_TranslucentBackground, False)

        popup_layout = QVBoxLayout(self.popup)
        popup_layout.setContentsMargins(10, 8, 10, 8)
        popup_layout.setSpacing(6)

        # Header with Select All / Clear All
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(6)

        hdr_title = QLabel(title)
        hdr_title.setStyleSheet("font-size: 11px; font-weight: 700; color: #1e293b;")
        hdr.addWidget(hdr_title)
        hdr.addStretch()

        btn_all = QPushButton("All")
        btn_all.setObjectName("popupLinkBtn")
        btn_all.setCursor(Qt.PointingHandCursor)
        btn_all.clicked.connect(self.select_all)
        hdr.addWidget(btn_all)

        sep = QLabel("•")
        sep.setStyleSheet("color: #cbd5e1; font-size: 10px;")
        hdr.addWidget(sep)

        btn_none = QPushButton("Clear")
        btn_none.setObjectName("popupLinkBtn")
        btn_none.setCursor(Qt.PointingHandCursor)
        btn_none.clicked.connect(self.clear_all)
        hdr.addWidget(btn_none)

        popup_layout.addLayout(hdr)

        # Divider
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: #e2e8f0;")
        popup_layout.addWidget(div)

        # Checkbox container
        for opt in options:
            opt_str = str(opt)
            cb = QCheckBox(f"{prefix}{opt_str}" if prefix else opt_str)
            cb.setObjectName("multiSelectCheckbox")
            cb.setCursor(Qt.PointingHandCursor)
            cb.stateChanged.connect(self._on_check_changed)
            popup_layout.addWidget(cb)
            self._checkboxes[opt_str] = cb

        # Set default selections
        defaults = default_selected if default_selected is not None else options
        for opt in defaults:
            opt_str = str(opt)
            if opt_str in self._checkboxes:
                self._checkboxes[opt_str].setChecked(True)

        self._update_summary()
        self._apply_styles()

    def _apply_styles(self):
        self.setStyleSheet("""
            QPushButton#multiSelectBtn {
                background: #ffffff;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 5px 10px;
                font-size: 11.5px;
                font-weight: 600;
                text-align: left;
                min-height: 28px;
            }
            QPushButton#multiSelectBtn:hover {
                background: #f8fafc;
                border-color: #94a3b8;
            }
            QFrame#multiSelectPopup {
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            }
            QPushButton#popupLinkBtn {
                background: transparent;
                border: none;
                color: #2563eb;
                font-size: 10.5px;
                font-weight: 600;
                padding: 1px 3px;
            }
            QPushButton#popupLinkBtn:hover {
                text-decoration: underline;
                color: #1d4ed8;
            }
            QCheckBox#multiSelectCheckbox {
                color: #1e293b;
                font-size: 11.5px;
                font-weight: 500;
                spacing: 6px;
                padding: 2px 0;
            }
            QCheckBox#multiSelectCheckbox::indicator {
                width: 14px;
                height: 14px;
                border: 1.5px solid #cbd5e1;
                border-radius: 3px;
                background: #ffffff;
            }
            QCheckBox#multiSelectCheckbox::indicator:checked {
                background: #2563eb;
                border-color: #2563eb;
            }
        """)

    def toggle_popup(self):
        if self.popup.isVisible():
            self.popup.hide()
        else:
            btn_pos = self.btn.mapToGlobal(QPoint(0, self.btn.height() + 2))
            self.popup.setMinimumWidth(max(140, self.btn.width()))
            self.popup.adjustSize()
            self.popup.move(btn_pos)
            self.popup.show()

    def _on_check_changed(self):
        self._update_summary()
        self.selectionChanged.emit(self.selected_values())

    def _update_summary(self):
        selected = self.selected_values()
        if not selected:
            txt = "None selected  ▼"
        elif len(selected) == len(self.options):
            txt = f"All ({len(selected)})  ▼"
        elif len(selected) <= 3:
            items_str = ", ".join(f"{self.prefix}{val}" for val in selected)
            txt = f"{items_str}  ▼"
        else:
            items_str = ", ".join(f"{self.prefix}{val}" for val in selected[:2])
            txt = f"{items_str} (+{len(selected) - 2})  ▼"
        self.btn.setText(txt)

    def select_all(self):
        for cb in self._checkboxes.values():
            cb.blockSignals(True)
            cb.setChecked(True)
            cb.blockSignals(False)
        self._on_check_changed()

    def clear_all(self):
        for cb in self._checkboxes.values():
            cb.blockSignals(True)
            cb.setChecked(False)
            cb.blockSignals(False)
        self._on_check_changed()

    def selected_values(self) -> list[float | int]:
        results = []
        for opt in self.options:
            opt_str = str(opt)
            if self._checkboxes.get(opt_str, None) and self._checkboxes[opt_str].isChecked():
                try:
                    num = float(opt) if "." in opt_str else int(opt)
                except ValueError:
                    num = opt
                results.append(num)
        return results

    def set_selected_values(self, values: list[float | int | str]):
        vals_str = set()
        for v in values:
            vals_str.add(str(v))
            try:
                f = float(v)
                if f.is_integer():
                    vals_str.add(str(int(f)))
                    vals_str.add(f"{f:.1f}")
            except (ValueError, TypeError):
                pass

        for opt_str, cb in self._checkboxes.items():
            cb.blockSignals(True)
            cb.setChecked(opt_str in vals_str)
            cb.blockSignals(False)
        self._update_summary()
