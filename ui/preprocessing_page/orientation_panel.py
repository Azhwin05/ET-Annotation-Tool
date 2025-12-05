from PyQt6.QtWidgets import QWidget, QVBoxLayout, QCheckBox, QLabel
from ui.widgets.no_scroll_widgets import NoScrollComboBox

from PyQt6.QtCore import Qt

class OrientationPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        self.auto_orient = QCheckBox("Auto-orient using EXIF metadata")
        self.auto_orient.setStyleSheet("color: #CCCCCC; font-size: 13px;")
        layout.addWidget(self.auto_orient)

        format_label = QLabel("Convert all images to format:")
        format_label.setStyleSheet("color: #AAAAAA; font-size: 12px; margin-top: 8px;")
        layout.addWidget(format_label)

        self.format_combo = NoScrollComboBox()
        self.format_combo.addItems(["JPG", "PNG"])
        self.format_combo.setStyleSheet(self.combo_style())
        layout.addWidget(self.format_combo)

        color_label = QLabel("Force color mode:")
        color_label.setStyleSheet("color: #AAAAAA; font-size: 12px; margin-top: 8px;")
        layout.addWidget(color_label)

        self.color_combo = NoScrollComboBox()
        self.color_combo.addItems(["RGB", "BGR", "Grayscale"])
        self.color_combo.setStyleSheet(self.combo_style())
        layout.addWidget(self.color_combo)

    def combo_style(self):
        return """
            QComboBox {
                background-color: #2E2E3E;
                color: white;
                border: 1px solid #5A5AFF;
                border-radius: 5px;
                padding: 6px;
            }
            QComboBox QAbstractItemView {
                background-color: #1E1E2E;
                color: white;
                selection-background-color: #3E3E5E;
            }
        """

    def get_config(self):
        """Return the orientation/format settings as a dict"""
        return {
            "auto_orient": self.auto_orient.isChecked(),
            "format": self.format_combo.currentText(),
            "color_mode": self.color_combo.currentText()
        }
