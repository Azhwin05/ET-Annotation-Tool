from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QHBoxLayout


class RunExportPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QHBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 10, 20, 10)

        # === Run Augmentation (Green) ===
        self.run_btn = QPushButton("▶ Run Augmentation")
        self.run_btn.setFixedHeight(45)
        self.run_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                border: none;
                border-radius: 8px;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
            }
        """)

        # === Export Dataset (Blue) ===
        self.export_btn = QPushButton("💾 Export Dataset")
        self.export_btn.setFixedHeight(45)
        self.export_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                border: none;
                border-radius: 8px;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #0069d9;
            }
            QPushButton:pressed {
                background-color: #0056b3;
            }
        """)

        # Add buttons to layout
        layout.addWidget(self.run_btn)
        layout.addWidget(self.export_btn)
        self.setLayout(layout)
