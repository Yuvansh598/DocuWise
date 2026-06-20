"""
ui/main_window.py — Main application window for DocuWise.

Features:
  - Dark theme with improved colors and contrast
  - Clickable stat cards for filtering
  - Percentage-based progress bar during scanning
  - Drive/partition scan option
  - Real-time progress updates
"""

from __future__ import annotations

import os
import shutil
from typing import Optional
from pathlib import Path
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QColor, QAction
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QLabel, QPushButton, QProgressBar,
    QFileDialog, QGroupBox, QTreeWidget, QTreeWidgetItem,
    QStatusBar, QFrame, QSizePolicy,
    QMessageBox, QHeaderView, QScrollArea,
    QDialog, QDialogButtonBox, QComboBox, QMenu,
)

from core.database import _connect, init_db
from core.pipeline import run_full_scan
from ui.document_table import DocumentTableWidget
from ui.file_actions import make_context_menu, open_document


# ---------------------------------------------------------------------------
# Dark Theme Stylesheet
# ---------------------------------------------------------------------------

def apply_dark_theme(app: QApplication) -> None:
    """Apply modern dark theme to the entire application."""
    dark_stylesheet = """
    QMainWindow, QDialog {
        background-color: #0b1120;
    }
    QWidget {
        color: #f8fafc;
        font-family: 'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif;
    }
    QFrame#toolbar {
        background-color: #151f32;
        border: 1px solid #223049;
        border-radius: 8px;
    }
    QPushButton {
        background-color: #1e293b;
        color: #f8fafc;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 8px 16px;
        font-weight: 600;
        font-size: 11px;
    }
    QPushButton:hover {
        background-color: #334155;
        border-color: #475569;
    }
    QPushButton:pressed {
        background-color: #1e293b;
        border-color: #334155;
    }
    QPushButton:disabled {
        background-color: #0f172a;
        color: #64748b;
        border-color: #1e293b;
    }
    QPushButton#btn_drive {
        background-color: #0284c7;
        color: #ffffff;
        border: none;
    }
    QPushButton#btn_drive:hover {
        background-color: #0ea5e9;
    }
    QPushButton#btn_drive:pressed {
        background-color: #0369a1;
    }
    QPushButton#btn_scan {
        background-color: #2563eb;
        color: #ffffff;
        border: none;
    }
    QPushButton#btn_scan:hover {
        background-color: #3b82f6;
    }
    QPushButton#btn_scan:pressed {
        background-color: #1d4ed8;
    }
    QPushButton#btn_organize {
        background-color: #10b981;
        color: #ffffff;
        border: none;
    }
    QPushButton#btn_organize:hover {
        background-color: #059669;
    }
    QPushButton#btn_organize:pressed {
        background-color: #047857;
    }
    QPushButton#btn_organize:disabled {
        background-color: #0f172a;
        color: #64748b;
        border-color: #1e293b;
    }
    QLineEdit, QTextEdit, QComboBox {
        background-color: #151f32;
        color: #f8fafc;
        border: 1px solid #223049;
        border-radius: 6px;
        padding: 6px 12px;
    }
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
        border: 1px solid #3b82f6;
    }
    QProgressBar {
        background-color: #151f32;
        border: 1px solid #223049;
        border-radius: 6px;
        text-align: center;
        color: #ffffff;
        font-weight: bold;
        padding: 2px;
    }
    QProgressBar::chunk {
        background-color: #10b981;
        border-radius: 5px;
    }
    QTableView, QTreeWidget {
        background-color: #0f172a;
        alternate-background-color: #151f32;
        color: #f8fafc;
        gridline-color: #223049;
        border: 1px solid #223049;
        border-radius: 8px;
    }
    QTableView::item:selected, QTreeWidget::item:selected {
        background-color: #2563eb;
        color: #ffffff;
    }
    QHeaderView::section {
        background-color: #1e293b;
        color: #94a3b8;
        padding: 8px;
        border: none;
        border-bottom: 1px solid #223049;
        font-weight: bold;
    }
    QStatusBar {
        background-color: #0b1120;
        color: #94a3b8;
        border-top: 1px solid #223049;
    }
    QGroupBox {
        color: #f8fafc;
        border: 1px solid #223049;
        border-radius: 8px;
        margin-top: 12px;
        font-weight: bold;
        padding-top: 12px;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 10px;
        padding: 0 5px;
    }
    QScrollBar:vertical {
        border: none;
        background: #0f172a;
        width: 10px;
        margin: 0px 0 0px 0;
    }
    QScrollBar::handle:vertical {
        background: #334155;
        min-height: 20px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical:hover {
        background: #475569;
    }
    QScrollBar:horizontal {
        border: none;
        background: #0f172a;
        height: 10px;
        margin: 0px 0 0px 0;
    }
    QScrollBar::handle:horizontal {
        background: #334155;
        min-width: 20px;
        border-radius: 5px;
    }
    QScrollBar::handle:horizontal:hover {
        background: #475569;
    }
    QLabel {
        color: #f8fafc;
    }
    """
    app.setStyleSheet(dark_stylesheet)


# ---------------------------------------------------------------------------
# Background scan worker
# ---------------------------------------------------------------------------

class _ScanWorker(QObject):
    finished = pyqtSignal(dict)
    error    = pyqtSignal(str)
    progress = pyqtSignal(int, int, str, int)  # current, total, filename, percent

    def __init__(self, folder: str):
        super().__init__()
        self._folder = folder

    def run(self):
        try:
            def progress_callback(current, total, filename, percent):
                self.progress.emit(current, total, filename, percent)
            
            self.finished.emit(run_full_scan(self._folder, progress_callback=progress_callback))
        except Exception as exc:
            self.error.emit(str(exc))


# ---------------------------------------------------------------------------
# Stat card
# ---------------------------------------------------------------------------

class _StatCard(QFrame):
    clicked = pyqtSignal()
    
    def __init__(self, label: str, value: str = "—",
                 color: str = "#0e639c", tooltip: str = "", parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFrameShadow(QFrame.Shadow.Plain)
        self.setLineWidth(2)
        self.setMinimumWidth(120)
        self.setMinimumHeight(100)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._base_color = color
        self._is_hovered = False
        if tooltip:
            self.setToolTip(tooltip)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        self._value_lbl = QLabel(value)
        vf = QFont()
        vf.setPointSize(24)
        vf.setBold(True)
        self._value_lbl.setFont(vf)
        self._value_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._value_lbl.setStyleSheet(f"color: {color}; font-weight: bold;")

        self._label_lbl = QLabel(label)
        lf = QFont()
        lf.setPointSize(9)
        lf.setBold(True)
        self._label_lbl.setFont(lf)
        self._label_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label_lbl.setStyleSheet("color: #94a3b8;")

        layout.addWidget(self._value_lbl)
        layout.addWidget(self._label_lbl)
        self._update_style()

    def _update_style(self):
        color = self._base_color if self._is_hovered else "#223049"
        bg = "#151f32" if self._is_hovered else "#131824"
        self.setStyleSheet(f"""
            _StatCard {{
                background-color: {bg};
                border: 1px solid {color};
                border-radius: 10px;
            }}
        """)

    def _lighten_color(self, hex_color: str) -> str:
        hex_color = hex_color.lstrip('#')
        rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        lighter = tuple(min(255, int(c * 1.2)) for c in rgb)
        return '#{:02x}{:02x}{:02x}'.format(*lighter)

    def set_value(self, value: str | int):
        self._value_lbl.setText(str(value))

    def mousePressEvent(self, event):
        """Emit clicked signal when the card is clicked."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)
    
    def enterEvent(self, event):
        """Highlight on hover."""
        self._is_hovered = True
        self._update_style()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """Reset on leave."""
        self._is_hovered = False
        self._update_style()
        super().leaveEvent(event)


# ---------------------------------------------------------------------------
# Collapsible section
# ---------------------------------------------------------------------------

class _CollapsibleSection(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self._title_base = title
        self._expanded = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._toggle = QPushButton(f"▶  {title}")
        self._toggle.setCheckable(True)
        self._toggle.setChecked(False)
        self._toggle.setStyleSheet(
            "QPushButton { text-align: left; padding: 8px 12px; font-weight: bold;"
            " background: #151f32; border: 1px solid #223049; border-radius: 6px; }"
            " QPushButton:hover { background: #1e293b; border-color: #334155; }"
            " QPushButton:checked { background: #1e293b; }"
        )
        self._toggle.toggled.connect(self._on_toggled)
        layout.addWidget(self._toggle)

        self._content = QWidget()
        self._content.setVisible(False)
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self._content)

    def _on_toggled(self, checked: bool):
        self._expanded = checked
        self._content.setVisible(checked)
        self._update_button_text()

    def _update_button_text(self):
        arrow = "▼" if self._expanded else "▶"
        self._toggle.setText(f"{arrow}  {self._title_base}")

    def set_title(self, title: str):
        self._title_base = title
        self._update_button_text()

    def content_layout(self) -> QVBoxLayout:
        return self._content_layout


# ---------------------------------------------------------------------------
# Duplicates panel
# ---------------------------------------------------------------------------

class _DuplicatesPanel(_CollapsibleSection):
    def __init__(self, parent=None):
        super().__init__("Duplicates  (0)", parent)

        self._savings_lbl = QLabel()
        self._savings_lbl.setStyleSheet("color: #ef4444; font-weight: bold; padding: 2px 0;")
        self._savings_lbl.setVisible(False)
        self.content_layout().addWidget(self._savings_lbl)

        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["File A", "File B", "Score", "Type"])
        self._tree.setAlternatingRowColors(True)
        self._tree.setMinimumHeight(130)
        h = self._tree.header()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.content_layout().addWidget(self._tree)

        # Context menu policy for the tree
        self._tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tree.customContextMenuRequested.connect(self._on_context_menu)

        # Clear All Duplicates Button
        self._btn_clear_all = QPushButton("🧹  Resolve All Duplicates")
        self._btn_clear_all.setObjectName("btn_clear_all")
        self._btn_clear_all.setToolTip("Automatically delete all duplicate files (keeping one of each pair)")
        self._btn_clear_all.setStyleSheet("""
            QPushButton#btn_clear_all {
                background-color: #ef4444;
                color: #ffffff;
                border: none;
                margin-top: 4px;
            }
            QPushButton#btn_clear_all:hover {
                background-color: #dc2626;
            }
            QPushButton#btn_clear_all:pressed {
                background-color: #b91c1c;
            }
        """)
        self._btn_clear_all.clicked.connect(self._on_clear_all_clicked)
        self.content_layout().addWidget(self._btn_clear_all)

    def refresh(self):
        self._tree.clear()
        
        # Load duplicates from DB
        from core.database import get_all_relationships
        try:
            relationships = get_all_relationships()
        except Exception:
            relationships = []
            
        dup_rels = [r for r in relationships if r["relationship_type"] in ("duplicate", "similar")]
        self.set_title(f"Duplicates  ({len(dup_rels)})")
        
        total_savings_kb = 0
        for rel in dup_rels:
            item = QTreeWidgetItem(self._tree)
            item.setText(0, rel["source_filename"])
            item.setText(1, rel["target_filename"])
            item.setText(2, f"{rel['similarity_score']:.2f}")
            item.setText(3, rel["relationship_type"].capitalize())
            
            # User roles for context menu
            item.setData(0, Qt.ItemDataRole.UserRole, rel["source_file_path"])
            item.setData(1, Qt.ItemDataRole.UserRole, rel["target_file_path"])
            item.setData(2, Qt.ItemDataRole.UserRole, rel["id"])
            item.setData(3, Qt.ItemDataRole.UserRole, rel["source_document_id"])
            item.setData(4, Qt.ItemDataRole.UserRole, rel["target_document_id"])
            
            if rel["relationship_type"] == "duplicate" and rel["target_size_kb"]:
                total_savings_kb += rel["target_size_kb"]
                
        if total_savings_kb > 0:
            mb = total_savings_kb / 1024
            self._savings_lbl.setText(f"Potential Savings: {mb:.1f} MB")
            self._savings_lbl.setVisible(True)
            self._btn_clear_all.setVisible(True)
        else:
            self._savings_lbl.setVisible(False)
            self._btn_clear_all.setVisible(len(dup_rels) > 0)

    def _on_context_menu(self, pos):
        item = self._tree.itemAt(pos)
        if not item:
            return
            
        menu = QMenu(self)
        
        path_a = item.data(0, Qt.ItemDataRole.UserRole)
        path_b = item.data(1, Qt.ItemDataRole.UserRole)
        name_a = item.text(0)
        name_b = item.text(1)
        
        act_open_a = QAction(f"Open {name_a}", self)
        act_open_b = QAction(f"Open {name_b}", self)
        
        act_keep_a = QAction(f"Keep {name_a} (Delete {name_b})", self)
        act_keep_b = QAction(f"Keep {name_b} (Delete {name_a})", self)
        
        act_open_a.triggered.connect(lambda: open_document(path_a, self))
        act_open_b.triggered.connect(lambda: open_document(path_b, self))
        
        main_win = self.window()
        if main_win and hasattr(main_win, "resolve_duplicate"):
            act_keep_a.triggered.connect(lambda: main_win.resolve_duplicate(path_b, name_b))
            act_keep_b.triggered.connect(lambda: main_win.resolve_duplicate(path_a, name_a))
            
        menu.addAction(act_open_a)
        menu.addAction(act_open_b)
        menu.addSeparator()
        menu.addAction(act_keep_a)
        menu.addAction(act_keep_b)
        menu.exec(self._tree.viewport().mapToGlobal(pos))

    def _on_clear_all_clicked(self):
        main_win = self.window()
        if main_win and hasattr(main_win, "resolve_all_duplicates"):
            main_win.resolve_all_duplicates()


# ---------------------------------------------------------------------------
# Image PDF panel
# ---------------------------------------------------------------------------

class _ImagePDFPanel(_CollapsibleSection):
    def __init__(self, parent=None):
        super().__init__("Image-only PDFs  (0)", parent)
        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["Filename", "Note"])
        self._tree.setAlternatingRowColors(True)
        self._tree.setMinimumHeight(90)
        h = self._tree.header()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.content_layout().addWidget(self._tree)

    def refresh(self):
        self._tree.clear()
        self.set_title(f"Image-only PDFs  (0)")


# ---------------------------------------------------------------------------
# Missing files panel
# ---------------------------------------------------------------------------

class _MissingPanel(_CollapsibleSection):
    def __init__(self, parent=None):
        super().__init__("Missing Files  (0)", parent)
        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["Filename", "Original Path", "Status"])
        self._tree.setAlternatingRowColors(True)
        self._tree.setMinimumHeight(90)
        h = self._tree.header()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.content_layout().addWidget(self._tree)

    def refresh(self):
        self._tree.clear()
        self.set_title(f"Missing Files  (0)")


# ---------------------------------------------------------------------------
# Category distribution panel
# ---------------------------------------------------------------------------

class _CategoryPanel(_CollapsibleSection):
    def __init__(self, parent=None):
        super().__init__("Category Distribution", parent)
        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setContentsMargins(2, 2, 2, 2)
        self._container_layout.setSpacing(4)
        self.content_layout().addWidget(self._container)

    def refresh(self):
        while self._container_layout.count():
            item = self._container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.set_title("Category Distribution")


# ---------------------------------------------------------------------------
# Drive Selection Dialog
# ---------------------------------------------------------------------------

class DriveSelectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Drive to Scan")
        self.setMinimumWidth(300)
        self.resize(320, 150)
        
        # Apply dark theme styling to dialog
        self.setStyleSheet("""
            QDialog {
                background-color: #0b1120;
                border: 1px solid #223049;
            }
            QLabel {
                font-size: 12px;
                color: #94a3b8;
            }
            QComboBox {
                font-size: 13px;
                padding: 6px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        label = QLabel("Select a drive to start scanning:")
        layout.addWidget(label)
        
        self.combo = QComboBox()
        import os
        drives = [f"{chr(i)}:\\" for i in range(65, 91) if os.path.exists(f"{chr(i)}:\\")]
        self.combo.addItems(drives)
        layout.addWidget(self.combo)
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            Qt.Orientation.Horizontal,
            self
        )
        
        ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        ok_btn.setText("Scan Drive")
        ok_btn.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
            }
            QPushButton:hover {
                background-color: #0ea5e9;
            }
        """)
        
        cancel_btn = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
    def selected_drive(self) -> str:
        return self.combo.currentText()


# ---------------------------------------------------------------------------
# Main Window
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._folder: Optional[str] = None
        self._scan_thread: Optional[QThread] = None
        self._scan_worker: Optional[_ScanWorker] = None
        
        # Clear database to start with a fresh slate on launch
        from core.database import clear_db
        try:
            clear_db()
        except Exception:
            pass

        init_db()
        self._build_ui()
        self._refresh_stats()

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.setWindowTitle("DocuWise — Intelligent Document Manager")
        self.resize(1400, 900)
        self.setMinimumSize(900, 600)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        root.addWidget(self._build_toolbar())
        root.addLayout(self._build_stats_row())

        # Progress bar with percentage display
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setMaximumHeight(28)
        self._progress_bar.setVisible(False)
        self._progress_bar.setFormat("%p% - %v/%m files processed")
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._progress_bar)

        # Main content area
        h_splitter = QSplitter(Qt.Orientation.Horizontal)
        h_splitter.setChildrenCollapsible(False)

        self._doc_table = DocumentTableWidget()
        h_splitter.addWidget(self._doc_table)

        # Right panel — scrollable stack of collapsible sections
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.Shape.NoFrame)
        right_scroll.setMinimumWidth(320)
        right_scroll.setMaximumWidth(400)

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        self._dup_panel    = _DuplicatesPanel()
        self._img_panel    = _ImagePDFPanel()
        self._missing_panel = _MissingPanel()
        self._cat_panel    = _CategoryPanel()

        right_layout.addWidget(self._dup_panel)
        right_layout.addWidget(self._img_panel)
        right_layout.addWidget(self._missing_panel)
        right_layout.addWidget(self._cat_panel)
        right_layout.addStretch()

        right_scroll.setWidget(right_widget)
        h_splitter.addWidget(right_scroll)
        h_splitter.setSizes([1020, 360])

        root.addWidget(h_splitter, stretch=1)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_bar.showMessage("✓ Ready. Browse a folder or drive to begin.")

        self._dup_panel.refresh()
        self._img_panel.refresh()
        self._missing_panel.refresh()
        self._cat_panel.refresh()

    def _build_toolbar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("toolbar")
        bar.setFrameShape(QFrame.Shape.StyledPanel)
        bar.setFrameShadow(QFrame.Shadow.Raised)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        title = QLabel("📁 DocuWise")
        tf = QFont()
        tf.setPointSize(16)
        tf.setBold(True)
        title.setFont(tf)
        title.setStyleSheet("color: #2563eb; font-weight: bold;")
        layout.addWidget(title)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        sep.setStyleSheet("background-color: #1e293b;")
        layout.addWidget(sep)

        self._folder_label = QLabel("📂 No folder selected")
        self._folder_label.setStyleSheet("color: #94a3b8; font-style: italic;")
        self._folder_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout.addWidget(self._folder_label, stretch=1)

        self._btn_drive = QPushButton("💾  Scan Drive")
        self._btn_drive.setObjectName("btn_drive")
        self._btn_drive.setMinimumHeight(36)
        self._btn_drive.setMinimumWidth(120)
        self._btn_drive.setToolTip("Select a drive/partition to scan")
        self._btn_drive.clicked.connect(self._on_scan_drive)

        self._btn_scan = QPushButton("▶  Scan Folder")
        self._btn_scan.setObjectName("btn_scan")
        self._btn_scan.setMinimumHeight(36)
        self._btn_scan.setMinimumWidth(120)
        self._btn_scan.setEnabled(True)
        self._btn_scan.setToolTip("Select a folder and start scanning documents")
        self._btn_scan.clicked.connect(self._on_scan_folder)

        self._btn_refresh = QPushButton("⟳  Refresh")
        self._btn_refresh.setObjectName("btn_refresh")
        self._btn_refresh.setMinimumHeight(36)
        self._btn_refresh.setMinimumWidth(100)
        self._btn_refresh.setToolTip("Reload data without re-scanning")
        self._btn_refresh.clicked.connect(self._on_refresh)

        self._btn_organize = QPushButton("📁  Organize")
        self._btn_organize.setObjectName("btn_organize")
        self._btn_organize.setMinimumHeight(36)
        self._btn_organize.setMinimumWidth(100)
        self._btn_organize.setToolTip("Organize files into subfolders by category")
        self._btn_organize.clicked.connect(self._on_organize)

        layout.addWidget(self._btn_drive)
        layout.addWidget(self._btn_scan)
        layout.addWidget(self._btn_refresh)
        layout.addWidget(self._btn_organize)
        return bar

    def _build_stats_row(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(8)

        self._card_total      = _StatCard("Total Documents",  "—", "#3b82f6",
                                          "Click to see all documents")
        self._card_embedded   = _StatCard("Embedded",         "—", "#10b981",
                                          "Click to filter embedded documents")
        self._card_image      = _StatCard("Image PDFs",       "—", "#60a5fa",
                                          "Click to filter image-only PDFs")
        self._card_duplicates = _StatCard("Duplicates",       "—", "#a5f3fc",
                                          "Click to view duplicate pairs")
        self._card_missing    = _StatCard("Missing",          "—", "#94a3b8",
                                          "Click to filter missing files")
        self._card_failed     = _StatCard("Failed",           "—", "#ef4444",
                                          "Click to filter failed documents")

        self._card_total.clicked.connect(self._on_card_total_clicked)
        self._card_embedded.clicked.connect(lambda: self._doc_table.set_status_filter("embedded"))
        self._card_image.clicked.connect(lambda: self._doc_table.set_status_filter("image_only"))
        self._card_duplicates.clicked.connect(self._on_card_duplicates_clicked)
        self._card_missing.clicked.connect(lambda: self._doc_table.set_status_filter("missing"))
        self._card_failed.clicked.connect(lambda: self._doc_table.set_status_filter("failed"))

        for card in [self._card_total, self._card_embedded, self._card_image,
                     self._card_duplicates, self._card_missing, self._card_failed]:
            layout.addWidget(card)
        return layout

    # ── Stats ─────────────────────────────────────────────────────────────────

    def _refresh_stats(self):
        try:
            conn = _connect()
            row = conn.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN processing_status='embedded'   THEN 1 ELSE 0 END) AS embedded,
                    SUM(CASE WHEN processing_status='image_only' THEN 1 ELSE 0 END) AS image_only,
                    SUM(CASE WHEN processing_status='failed'     THEN 1 ELSE 0 END) AS failed,
                    SUM(CASE WHEN processing_status='missing'    THEN 1 ELSE 0 END) AS missing
                FROM documents
            """).fetchone()
            dup_row = conn.execute("""
                SELECT COUNT(*) FROM document_relationships
                WHERE relationship_type = 'duplicate'
            """).fetchone()
            conn.close()

            self._card_total.set_value(row[0] or 0)
            self._card_embedded.set_value(row[1] or 0)
            self._card_image.set_value(row[2] or 0)
            self._card_duplicates.set_value(dup_row[0] or 0)
            self._card_missing.set_value(row[4] or 0)
            self._card_failed.set_value(row[3] or 0)
        except Exception as exc:
            self._status_bar.showMessage(f"Stats error: {exc}")

    # ── Actions ───────────────────────────────────────────────────────────────

    def _on_scan_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Folder to Scan",
            self._folder or os.path.expanduser("~"),
        )
        if folder:
            self._folder = folder
            self._folder_label.setText(f"📂 {folder}")
            self._folder_label.setStyleSheet("color: #10b981; font-style: normal;")
            self._status_bar.showMessage(f"✓ Folder selected: {folder}. Starting scan...")
            self._on_scan()

    def _on_scan_drive(self):
        """Open drive selection dialog and automatically scan."""
        dialog = DriveSelectionDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            drive_path = dialog.selected_drive()
            if drive_path:
                self._folder = drive_path
                self._folder_label.setText(f"💾 {drive_path}")
                self._folder_label.setStyleSheet("color: #10b981; font-style: normal;")
                self._btn_scan.setEnabled(True)
                self._status_bar.showMessage(f"✓ Drive selected: {drive_path}. Starting scan...")
                # Automatically start scanning
                self._on_scan()

    def _on_scan(self):
        if not self._folder or (self._scan_thread and self._scan_thread.isRunning()):
            return
        self._set_scanning(True)
        self._status_bar.showMessage(f"⏳ Scanning '{self._folder}'…")

        self._scan_thread = QThread()
        self._scan_worker = _ScanWorker(self._folder)
        self._scan_worker.moveToThread(self._scan_thread)

        self._scan_thread.started.connect(self._scan_worker.run)
        self._scan_worker.finished.connect(self._on_scan_finished)
        self._scan_worker.error.connect(self._on_scan_error)
        self._scan_worker.progress.connect(self._on_scan_progress)
        self._scan_worker.finished.connect(self._scan_thread.quit)
        self._scan_worker.error.connect(self._scan_thread.quit)
        self._scan_thread.finished.connect(lambda: self._set_scanning(False))

        self._scan_thread.start()

    def _on_scan_progress(self, current: int, total: int, filename: str, percent: int):
        """Update progress bar during scanning."""
        if total > 0:
            self._progress_bar.setMaximum(total)
            self._progress_bar.setValue(current)
            self._progress_bar.setFormat(f"{percent}% - {current}/{total} - {filename}")
            self._status_bar.showMessage(f"⏳ Processing {current}/{total}... ({percent}%)")

    def _reload_ui_data(self):
        """Query the database and refresh the document table, stats, and collapsible panels."""
        self._doc_table.refresh()
        self._dup_panel.refresh()
        self._img_panel.refresh()
        self._missing_panel.refresh()
        self._cat_panel.refresh()
        self._refresh_stats()

    def _on_refresh(self):
        from core.database import clear_db
        try:
            clear_db()
        except Exception:
            pass
        init_db()
        self._folder = None
        self._folder_label.setText("📂 No folder selected")
        self._folder_label.setStyleSheet("color: #94a3b8; font-style: italic;")
        self._reload_ui_data()
        self._status_bar.showMessage("✓ Reset completed. Previous scan results cleared.")

    def _on_card_total_clicked(self):
        """Total Documents card clicked — clear all filters."""
        self._doc_table.clear_filters()
        self._status_bar.showMessage("✓ Showing all documents.")

    def _on_card_duplicates_clicked(self):
        """Duplicates card clicked — expand duplicates panel."""
        self._dup_panel._toggle.setChecked(True)
        self._status_bar.showMessage("✓ Showing duplicate pairs.")

    def resolve_duplicate(self, file_to_delete: str, filename: str):
        """Prompt and delete the duplicate file from disk and database."""
        reply = QMessageBox.question(
            self,
            "Resolve Duplicate",
            f"Are you sure you want to permanently delete this duplicate file?\n\n{filename}\n\nPath: {file_to_delete}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                # Delete from disk
                if os.path.exists(file_to_delete):
                    os.remove(file_to_delete)
                
                # Delete from database
                conn = _connect()
                with conn:
                    # Deleting the document will cascade delete its relationships
                    conn.execute("DELETE FROM documents WHERE file_path = ?", (file_to_delete,))
                
                self._status_bar.showMessage(f"✓ Deleted duplicate: {filename}")
                self._reload_ui_data()
            except Exception as exc:
                QMessageBox.critical(self, "Error", f"Failed to delete duplicate: {exc}")

    def resolve_all_duplicates(self):
        """Bulk resolve all duplicate pairs by keeping original and deleting copy."""
        from core.database import get_all_relationships
        try:
            relationships = get_all_relationships()
        except Exception:
            relationships = []
            
        dup_rels = [r for r in relationships if r["relationship_type"] == "duplicate"]
        
        if not dup_rels:
            QMessageBox.information(self, "No Duplicates", "No duplicate files found to clear.")
            return
            
        reply = QMessageBox.question(
            self,
            "Clear All Duplicates",
            f"Are you sure you want to permanently delete all {len(dup_rels)} duplicate files?\n\nThis will keep the original (File A) and delete the copies (File B).",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            deleted_count = 0
            errors = []
            conn = _connect()
            with conn:
                for rel in dup_rels:
                    file_path = rel["target_file_path"]
                    filename = rel["target_filename"]
                    try:
                        if os.path.exists(file_path):
                            os.remove(file_path)
                        conn.execute("DELETE FROM documents WHERE file_path = ?", (file_path,))
                        deleted_count += 1
                    except Exception as exc:
                        errors.append(f"{filename}: {exc}")
                        
            if errors:
                err_msg = "\n".join(errors[:10])
                if len(errors) > 10:
                    err_msg += f"\n...and {len(errors) - 10} more."
                QMessageBox.warning(self, "Some Deletions Failed", f"Successfully cleared {deleted_count} duplicates.\n\nFailed on:\n{err_msg}")
            else:
                QMessageBox.information(self, "Clear Complete", f"Successfully cleared {deleted_count} duplicate files.")
                
            self._status_bar.showMessage(f"✓ Cleared {deleted_count} duplicates.")
            self._reload_ui_data()

    def _on_organize(self):
        """
        Organize files in the database by moving them into subfolders of their category.
        Preserves database paths, embeddings, and relationships.
        """
        if not self._folder:
            QMessageBox.information(
                self,
                "No Folder Selected",
                "Please scan a folder or drive first before organizing files."
            )
            return

        from core.database import get_all_documents, update_document_path
        
        try:
            docs = get_all_documents()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Database Error",
                f"Failed to fetch documents from database:\n{exc}"
            )
            return

        # Filter candidate files to organize
        candidates = []
        for doc in docs:
            file_path = doc.get("file_path")
            category = doc.get("category")
            status = doc.get("processing_status")
            
            if not file_path or not category:
                continue
            if status == "missing":
                continue
            
            # Check if file exists on disk
            if not os.path.exists(file_path):
                continue
                
            # Check if it is already in the category folder
            parent_dir = os.path.dirname(file_path)
            current_folder_name = os.path.basename(parent_dir)
            if current_folder_name.lower() == category.lower():
                continue
                
            candidates.append((doc["id"], file_path, category, doc.get("filename")))

        if not candidates:
            QMessageBox.information(
                self,
                "All Organized",
                "No documents need organizing. All documents are already in their category folders or do not have category tags yet."
            )
            return

        reply = QMessageBox.question(
            self,
            "Organize Documents",
            f"Are you sure you want to organize {len(candidates)} documents into their respective category folders?\n\nThis will move the files on disk and update their paths in DocuWise.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return

        moved_count = 0
        failed_count = 0
        errors = []

        for doc_id, src_path, category, filename in candidates:
            try:
                parent_dir = os.path.dirname(src_path)
                dest_dir = os.path.join(parent_dir, category)
                
                # Ensure destination directory exists
                os.makedirs(dest_dir, exist_ok=True)
                
                # Check for collision and get a unique name
                base, ext = os.path.splitext(filename)
                counter = 1
                new_filename = filename
                dest_path = os.path.join(dest_dir, new_filename)
                
                while os.path.exists(dest_path):
                    new_filename = f"{base}_{counter}{ext}"
                    dest_path = os.path.join(dest_dir, new_filename)
                    counter += 1
                
                # Move file on disk
                shutil.move(src_path, dest_path)
                
                # Update database
                update_document_path(doc_id, dest_path, new_filename)
                moved_count += 1
                
            except Exception as exc:
                failed_count += 1
                errors.append(f"{filename}: {exc}")

        # Refresh UI
        self._reload_ui_data()

        if errors:
            err_msg = "\n".join(errors[:10])
            if len(errors) > 10:
                err_msg += f"\n...and {len(errors) - 10} more."
            QMessageBox.warning(
                self,
                "Some Moves Failed",
                f"Successfully organized {moved_count} documents.\nFailed to move {failed_count} documents.\n\nErrors:\n{err_msg}"
            )
        else:
            QMessageBox.information(
                self,
                "Organization Complete",
                f"Successfully organized all {moved_count} documents!"
            )
            
        self._status_bar.showMessage(f"✓ Organized {moved_count} documents.")

    # ── Scan callbacks ────────────────────────────────────────────────────────

    def _on_scan_finished(self, result: dict):
        scan    = result.get("scan", {})
        pipe    = result.get("pipeline", {})
        rescue  = result.get("rescue", {})
        dups    = result.get("duplicates", {})
        missing = result.get("missing", 0)
        rescued = rescue.get("case_a_fixed", 0) + rescue.get("case_b_embedded", 0)

        parts = [f"{scan.get('total_files', 0)} files",
                 f"{pipe.get('processed', 0)} processed"]
        if rescued:  parts.append(f"{rescued} rescued")
        if missing:  parts.append(f"{missing} missing")
        parts.append(f"{dups.get('duplicates_found', 0)} duplicates")
        if pipe.get("failed", 0): parts.append(f"{pipe['failed']} failed")

        self._status_bar.showMessage("✓ Scan complete — " + " | ".join(parts))
        self._reload_ui_data()

    def _on_scan_error(self, error_msg: str):
        QMessageBox.critical(self, "⚠ Scan Error", f"The scan failed:\n\n{error_msg}")
        self._status_bar.showMessage("✗ Scan failed.")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _set_scanning(self, scanning: bool):
        self._btn_scan.setEnabled(not scanning)
        self._btn_drive.setEnabled(not scanning)
        self._btn_refresh.setEnabled(not scanning)
        self._btn_organize.setEnabled(not scanning)
        self._progress_bar.setVisible(scanning)
        if not scanning:
            self._progress_bar.setValue(0)

    def closeEvent(self, event):
        if self._scan_thread and self._scan_thread.isRunning():
            self._scan_thread.quit()
            self._scan_thread.wait(3000)
        event.accept()
