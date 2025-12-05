from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, QListWidget, QFileDialog, QHBoxLayout
)
from PyQt6.QtCore import Qt, pyqtSignal
import os

class DatasetLoaderPanel(QWidget):
    datasetLoaded = pyqtSignal(list)   # ✅ signal to notify PreprocessingPage

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        # Instruction label
        label = QLabel("Upload or select a dataset")
        label.setStyleSheet("color: #CCCCCC; font-size: 14px; margin-bottom: 8px;")
        layout.addWidget(label)

        # Buttons Row
        btn_row = QHBoxLayout()

        self.upload_btn = QPushButton("📂 Upload Images")
        self.upload_btn.setStyleSheet(self.button_style())
        self.upload_btn.clicked.connect(self.upload_dataset)
        btn_row.addWidget(self.upload_btn)

        self.select_btn = QPushButton("📁 Select Folder")
        self.select_btn.setStyleSheet(self.button_style())
        self.select_btn.clicked.connect(self.select_folder)
        btn_row.addWidget(self.select_btn)

        layout.addLayout(btn_row)

        # File list / preview
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: #1E1E2E;
                color: #E0E0E0;
                border: 1px solid #3A3A4A;
                border-radius: 6px;
                padding: 6px;
            }
            QListWidget::item:selected {
                background-color: #3E3E5E;
                color: white;
            }
        """)
        layout.addWidget(self.list_widget)

        # Internal dataset store
        self.dataset_paths = []

    def upload_dataset(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Images", "", "Images (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        if files:
            self.dataset_paths = files
            self.list_widget.clear()
            self.list_widget.addItems(files)
            self.datasetLoaded.emit(files)   # ✅ notify parent

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Dataset Folder")
        if folder:
            # collect all valid image files
            exts = (".png", ".jpg", ".jpeg", ".bmp", ".tiff")
            files = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(exts)]
            if files:
                self.dataset_paths = files
                self.list_widget.clear()
                self.list_widget.addItems(files)
                self.datasetLoaded.emit(files)   # ✅ notify parent

    def button_style(self):
        return """
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                color: white;
                padding: 8px 12px;
                border-radius: 6px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #3E3E5E; }
            QPushButton:pressed { background-color: #1E1E2E; }
        """
