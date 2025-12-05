# ui/conveyor_page.py
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QFileDialog, QGridLayout, QScrollArea, QHBoxLayout
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt


from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea, QGridLayout, QSlider
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt

class ConveyorPage(QWidget):
    def __init__(self, conveyor_dataset, parent=None):
        super().__init__(parent)
        self.conveyor_dataset = conveyor_dataset
        self.thumb_size = 150   # ✅ default thumbnail size

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # Title
        title = QLabel("🛠 Conveyor Belt Images")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: white;")
        layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)

        # ✅ Zoom Slider
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(100, 400)     # thumbnail size between 100px and 400px
        self.zoom_slider.setValue(self.thumb_size)
        self.zoom_slider.valueChanged.connect(self.on_zoom_changed)
        layout.addWidget(self.zoom_slider)

        # Scrollable grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_container = QWidget()
        self.grid = QGridLayout(self.scroll_container)
        self.grid.setContentsMargins(10, 10, 10, 10)
        self.grid.setSpacing(12)
        self.scroll_area.setWidget(self.scroll_container)
        layout.addWidget(self.scroll_area)

    # ✅ Slider handler
    def on_zoom_changed(self, value):
        self.thumb_size = value
        self.load_thumbnails()

    # ✅ External update
    def update_images(self, file_paths):
        self.conveyor_dataset.clear()
        self.conveyor_dataset.add_images(file_paths)
        self.load_thumbnails()

    # ✅ Reload previews
    def load_thumbnails(self):
        # Clear old previews
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        images = self.conveyor_dataset.get_all_images()
        for idx, path in enumerate(images):
            if os.path.exists(path):
                pixmap = QPixmap(path).scaled(
                    self.thumb_size, self.thumb_size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                lbl = QLabel()
                lbl.setPixmap(pixmap)
                lbl.setStyleSheet("border: 1px solid #5A5AFF; background-color: #101020;")
                row, col = divmod(idx, 4)
                self.grid.addWidget(lbl, row, col)
