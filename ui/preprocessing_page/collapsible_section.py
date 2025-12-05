from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QFrame, QSizePolicy
from PyQt6.QtCore import Qt

class CollapsibleSection(QWidget):
    def __init__(self, title: str, content_widget: QWidget, icon: str = "", parent=None):
        super().__init__(parent)

        # === Toggle Button (Header) ===
        self.toggle_button = QPushButton(f"{icon}  {title}")
        self.toggle_button.setCheckable(True)
        self.toggle_button.setChecked(False)
        self.toggle_button.clicked.connect(self.toggle)

        self.toggle_button.setStyleSheet("""
            QPushButton {
                background-color: #1E1E2E;
                color: #E0E0E0;
                padding: 12px;
                border: 1px solid #3A3A4A;
                border-radius: 8px;
                font-size: 15px;
                font-weight: bold;
                text-align: left;
            }
            QPushButton:hover { background-color: #2E2E3E; }
            QPushButton:checked { background-color: #3E3E5E; }
        """)
        self.toggle_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        # === Content Area ===
        self.content_area = QFrame()
        self.content_area.setStyleSheet("""
            QFrame {
                background-color: #151520;
                border: 1px solid #2E2E3E;
                border-radius: 8px;
            }
        """)
        self.content_area.setVisible(False)

        content_layout = QVBoxLayout(self.content_area)
        content_layout.addWidget(content_widget)
        content_layout.setContentsMargins(12, 12, 12, 12)

        # === Main Layout ===
        layout = QVBoxLayout(self)
        layout.addWidget(self.toggle_button)
        layout.addWidget(self.content_area)
        layout.setContentsMargins(0, 6, 0, 6)

    def toggle(self):
        self.content_area.setVisible(self.toggle_button.isChecked())
