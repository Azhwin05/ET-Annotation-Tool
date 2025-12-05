from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QScrollArea, QGridLayout, QLineEdit, QMenu, QMessageBox, 
    QInputDialog, QFileDialog, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QIcon, QFont, QAction, QCursor
from utils.project_manager import ProjectManager
import os

class ProjectCard(QFrame):
    def __init__(self, project_data, parent=None):
        super().__init__(parent)
        self.project_data = project_data
        self.setFixedSize(280, 180)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        
        # Setup UI
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        
        # Icon/Header
        header_layout = QHBoxLayout()
        icon_lbl = QLabel("📁")
        icon_lbl.setFont(QFont("Segoe UI", 24))
        header_layout.addWidget(icon_lbl)
        header_layout.addStretch()
        
        # Options Button (Three dots)
        self.btn_options = QPushButton("⋮")
        self.btn_options.setFixedSize(30, 30)
        self.btn_options.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #AAAAAA;
                font-size: 18px;
                border-radius: 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3A3A5C;
                color: white;
            }
        """)
        header_layout.addWidget(self.btn_options)
        layout.addLayout(header_layout)
        
        # Project Name
        name_lbl = QLabel(project_data["name"])
        name_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        name_lbl.setStyleSheet("color: white;")
        name_lbl.setWordWrap(True)
        layout.addWidget(name_lbl)
        
        # Path
        path_lbl = QLabel(project_data["path"])
        path_lbl.setFont(QFont("Segoe UI", 10))
        path_lbl.setStyleSheet("color: #8888AA;")
        path_lbl.setWordWrap(True)
        # Truncate path if too long
        metrics = path_lbl.fontMetrics()
        elided_path = metrics.elidedText(project_data["path"], Qt.TextElideMode.ElideMiddle, 240)
        path_lbl.setText(elided_path)
        layout.addWidget(path_lbl)
        
        # Last Modified
        date_lbl = QLabel(f"Modified: {project_data.get('last_modified', 'N/A')}")
        date_lbl.setFont(QFont("Segoe UI", 10))
        date_lbl.setStyleSheet("color: #666688;")
        layout.addWidget(date_lbl)
        
        layout.addStretch()
        
        # Styling
        self.setStyleSheet("""
            ProjectCard {
                background-color: #2A2A3C;
                border-radius: 15px;
                border: 1px solid #3A3A5C;
            }
            ProjectCard:hover {
                background-color: #323246;
                border: 1px solid #5A5AFF;
            }
        """)

class ProjectDashboard(QWidget):
    project_opened = pyqtSignal(str)  # Signal emitting project path

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project_manager = ProjectManager()
        self.setup_ui()
        self.load_projects()

    def setup_ui(self):
        self.setStyleSheet("background-color: #1E1E2E; color: white;")
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(30)

        # === Header Section ===
        header_layout = QHBoxLayout()
        
        # Title
        title_layout = QVBoxLayout()
        title = QLabel("Dashboard")
        title.setFont(QFont("Segoe UI", 32, QFont.Weight.Bold))
        subtitle = QLabel("Manage your annotation projects")
        subtitle.setFont(QFont("Segoe UI", 14))
        subtitle.setStyleSheet("color: #AAAAAA;")
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        header_layout.addLayout(title_layout)
        
        header_layout.addStretch()
        
        # Search Bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("🔍 Search projects...")
        self.search_bar.setFixedSize(300, 45)
        self.search_bar.setStyleSheet("""
            QLineEdit {
                background-color: #2A2A3C;
                border: 1px solid #3A3A5C;
                border-radius: 22px;
                padding: 0 20px;
                font-size: 14px;
                color: white;
            }
            QLineEdit:focus { border: 1px solid #5A5AFF; }
        """)
        self.search_bar.textChanged.connect(self.filter_projects)
        header_layout.addWidget(self.search_bar)
        
        # New Project Button
        self.btn_new = QPushButton("+ New Project")
        self.btn_new.setFixedSize(160, 45)
        self.btn_new.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_new.setStyleSheet("""
            QPushButton {
                background-color: #5A5AFF;
                color: white;
                border-radius: 22px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #7A7AFF; }
            QPushButton:pressed { background-color: #4A4AFF; }
        """)
        self.btn_new.clicked.connect(self.create_new_project)
        header_layout.addWidget(self.btn_new)
        
        main_layout.addLayout(header_layout)

        # === Projects Grid Area ===
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea { border: none; background-color: transparent; }
            QWidget { background-color: transparent; }
            QScrollBar:vertical {
                border: none;
                background: #2A2A3C;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #5A5AFF;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setSpacing(25)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        self.scroll_area.setWidget(self.grid_container)
        main_layout.addWidget(self.scroll_area)

    def load_projects(self, filter_text=""):
        # Clear existing items
        for i in reversed(range(self.grid_layout.count())): 
            self.grid_layout.itemAt(i).widget().setParent(None)

        projects = self.project_manager.projects
        row = 0
        col = 0
        max_cols = 4  # Number of columns in grid

        for proj in projects:
            if filter_text.lower() in proj["name"].lower():
                card = ProjectCard(proj)
                # Click event
                card.mousePressEvent = lambda e, p=proj: self.open_project(p)
                # Options menu
                card.btn_options.clicked.connect(lambda checked, p=proj, c=card: self.show_context_menu(p, c))
                
                self.grid_layout.addWidget(card, row, col)
                
                col += 1
                if col >= max_cols:
                    col = 0
                    row += 1

    def create_new_project(self):
        name, ok = QInputDialog.getText(self, "New Project", "Project Name:")
        if ok and name:
            folder = QFileDialog.getExistingDirectory(self, "Select Project Location")
            if folder:
                path = os.path.join(folder, name)
                new_proj = self.project_manager.create_project(name, location=path)
                self.load_projects()
                QMessageBox.information(self, "Success", f"Project '{name}' created!")

    def filter_projects(self, text):
        self.load_projects(text)

    def show_context_menu(self, proj, card_widget):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2A2A3C;
                color: white;
                border: 1px solid #3A3A5C;
                border-radius: 5px;
            }
            QMenu::item {
                padding: 8px 20px;
            }
            QMenu::item:selected {
                background-color: #5A5AFF;
            }
        """)
        
        open_action = menu.addAction("Open")
        open_action.triggered.connect(lambda: self.open_project(proj))
        
        dup_action = menu.addAction("Duplicate")
        dup_action.triggered.connect(lambda: self.duplicate_project(proj))
        
        del_action = menu.addAction("Delete")
        del_action.triggered.connect(lambda: self.delete_project(proj))
        
        # Show menu at button position
        menu.exec(card_widget.btn_options.mapToGlobal(card_widget.btn_options.rect().bottomLeft()))

    def open_project(self, proj):
        self.project_manager.update_project_timestamp(proj["id"])
        self.project_opened.emit(proj["path"])

    def duplicate_project(self, proj):
        new_name, ok = QInputDialog.getText(self, "Duplicate Project", f"Copy of {proj['name']} Name:")
        if ok and new_name:
            new_proj = self.project_manager.duplicate_project(proj["id"], new_name)
            if new_proj:
                self.load_projects()
                QMessageBox.information(self, "Success", "Project duplicated!")
            else:
                QMessageBox.warning(self, "Error", "Failed to duplicate project.")

    def delete_project(self, proj):
        confirm = QMessageBox.question(
            self, "Delete Project", 
            f"Are you sure you want to delete '{proj['name']}'?\nThis will remove it from the list.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self.project_manager.delete_project(proj["id"])
            self.load_projects()
