from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QCheckBox
from ui.widgets.no_scroll_widgets import NoScrollSpinBox, NoScrollComboBox

from PyQt6.QtCore import Qt

class ResizeCropPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        # Resize options
        resize_label = QLabel("Resize images to:")
        resize_label.setStyleSheet("color: #CCCCCC; font-size: 13px;")
        layout.addWidget(resize_label)

        self.resize_combo = NoScrollComboBox()
        self.resize_combo.addItems(["416x416", "640x640", "Custom"])
        self.resize_combo.setStyleSheet(self.combo_style())
        layout.addWidget(self.resize_combo)

        # Aspect ratio handling
        aspect_label = QLabel("Aspect ratio handling:")
        aspect_label.setStyleSheet("color: #CCCCCC; font-size: 13px; margin-top: 8px;")
        layout.addWidget(aspect_label)

        self.aspect_combo = NoScrollComboBox()
        self.aspect_combo.addItems(["Stretch", "Pad", "Crop"])
        self.aspect_combo.setStyleSheet(self.combo_style())
        layout.addWidget(self.aspect_combo)

        # Crop black borders option
        self.crop_black = QCheckBox("Remove black/empty borders")
        self.crop_black.setStyleSheet("color: #CCCCCC; font-size: 13px; margin-top: 8px;")
        layout.addWidget(self.crop_black)

        # Custom size inputs
        custom_label = QLabel("Custom size (px):")
        custom_label.setStyleSheet("color: #AAAAAA; font-size: 12px; margin-top: 8px;")
        layout.addWidget(custom_label)

        self.width_spin =NoScrollSpinBox()
        self.width_spin.setRange(1, 5000)
        self.width_spin.setStyleSheet(self.spin_style())
        layout.addWidget(self.width_spin)

        self.height_spin = NoScrollSpinBox()
        self.height_spin.setRange(1, 5000)
        self.height_spin.setStyleSheet(self.spin_style())
        layout.addWidget(self.height_spin)

    # ---------------------------
    # Styling helpers
    # ---------------------------
    def combo_style(self):
        return """
            QComboBox {
                background-color: #2E2E3E;
                color: white;
                border: 1px solid #5A5AFF;
                border-radius: 5px;
                padding: 6px;
            }
        """

    def spin_style(self):
     return """
        QSpinBox {
            background-color: #2E2E3E;
            color: white;
            border: 1px solid #5A5AFF;
            border-radius: 5px;
            padding: 4px;
            min-width: 80px;
        }
        QSpinBox::up-button {
            background-color: #3E3E5E;
            border-left: 1px solid #5A5AFF;
            width: 20px;
        }
        QSpinBox::up-button:hover {
            background-color: #5A5AFF;
        }
        QSpinBox::down-button {
            background-color: #3E3E5E;
            border-left: 1px solid #5A5AFF;
            width: 20px;
        }
        QSpinBox::down-button:hover {
            background-color: #5A5AFF;
        }
    """

    # ---------------------------
    # Config getter
    # ---------------------------
    def get_config(self):
        """Return resize & crop settings as a dict"""
        # Decide final size
        if self.resize_combo.currentText() == "416x416":
            size = (416, 416)
        elif self.resize_combo.currentText() == "640x640":
            size = (640, 640)
        else:  # Custom
            size = (self.width_spin.value(), self.height_spin.value())

        return {
            "resize": size,
            "resize_method": self.aspect_combo.currentText().lower(),  # stretch / pad / crop
            "crop_black": self.crop_black.isChecked()
        }
