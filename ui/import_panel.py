import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QFileDialog
from PyQt6.QtCore import Qt, pyqtSignal

class ImportPanel(QWidget):
    imagesImported = pyqtSignal(list)  # Signal to send selected image paths

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_images = []  # store imported images

        # Main layout
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Title label
        self.label = QLabel("Import Images or Folders to Start")
        self.label.setStyleSheet("color: white; font-size: 16px; margin-bottom: 20px;")
        layout.addWidget(self.label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Import Image button
        self.btn_import_image = QPushButton("Import Image")
        self.btn_import_image.setFixedSize(200, 40)
        self.btn_import_image.setStyleSheet(self.get_button_style())
        self.btn_import_image.clicked.connect(self.import_images)  # connect to method
        layout.addWidget(self.btn_import_image, alignment=Qt.AlignmentFlag.AlignCenter)

        # Import Folder button
        self.btn_import_folder = QPushButton("Import Folder")
        self.btn_import_folder.setFixedSize(200, 40)
        self.btn_import_folder.setStyleSheet(self.get_button_style())
        self.btn_import_folder.clicked.connect(self.import_folder)  # connect to method
        layout.addWidget(self.btn_import_folder, alignment=Qt.AlignmentFlag.AlignCenter)

        self.setLayout(layout)

    def get_button_style(self):
        """Button style for consistency"""
        return """
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                color: white;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #3E3E5E;
            }
        """

    def import_images(self):
        """Import individual image files"""
        files, _ = QFileDialog.getOpenFileNames(self, "Import Images", "", "Images (*.png *.jpg *.jpeg)")
        if files:
            self.selected_images = files
            self.imagesImported.emit(files)  # send to MainWindow

    def import_folder(self):
        """Import all images from a folder"""
        folder = QFileDialog.getExistingDirectory(self, "Import Folder")
        if folder:
            images = [os.path.join(folder, f) for f in os.listdir(folder)
                      if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            if images:
                self.selected_images = images
                self.imagesImported.emit(images)  # send to MainWindow
