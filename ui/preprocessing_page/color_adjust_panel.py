from PyQt6.QtWidgets import QWidget, QVBoxLayout, QCheckBox, QLabel, QHBoxLayout
from ui.widgets.no_scroll_widgets import NoScrollSlider

from PyQt6.QtCore import Qt

class ColorAdjustPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        # Options
        self.grayscale = QCheckBox("Convert to Grayscale")
        self.grayscale.setStyleSheet("color: #CCCCCC; font-size: 13px;")
        layout.addWidget(self.grayscale)

        self.equalize = QCheckBox("Auto-adjust contrast (Histogram Equalization)")
        self.equalize.setStyleSheet("color: #CCCCCC; font-size: 13px;")
        layout.addWidget(self.equalize)

        # Sliders (keep references)
        self.brightness_slider = self._create_slider("Brightness", layout)
        self.contrast_slider   = self._create_slider("Contrast", layout)
        self.saturation_slider = self._create_slider("Saturation", layout)
        self.hue_slider        = self._create_slider("Hue", layout)

        self.normalize = QCheckBox("Normalize pixel values (0–1 scaling)")
        self.normalize.setStyleSheet("color: #CCCCCC; font-size: 13px; margin-top: 6px;")
        layout.addWidget(self.normalize)

    def _create_slider(self, label_text, parent_layout):
     """Helper to create slider + label, return slider reference"""
     container = QWidget()
     container_layout = QHBoxLayout(container)  # horizontal row

    # Slider label (Brightness, Contrast, etc.)
     label = QLabel(label_text)
     label.setStyleSheet("color: #AAAAAA; font-size: 12px;")

    # Slider itself (NoScrollSlider prevents accidental scroll changes)
     slider = NoScrollSlider(Qt.Orientation.Horizontal)
     slider.setMinimum(-100)
     slider.setMaximum(100)
     slider.setValue(0)
     slider.setStyleSheet("""
        QSlider::groove:horizontal {
            background: #2E2E3E;
            height: 6px;
            border-radius: 3px;
        }
        QSlider::handle:horizontal {
            background: #5A5AFF;
            border-radius: 6px;
            width: 14px;
            margin: -4px 0;
        }
        QSlider::add-page:horizontal { background: #1E1E2E; }
        QSlider::sub-page:horizontal { background: #5A5AFF; }
    """)

    # Value label
     value_label = QLabel("0")
     value_label.setStyleSheet("color: white; font-size: 12px; min-width: 30px;")

    # Connect slider movement to update the value label
     slider.valueChanged.connect(lambda val: value_label.setText(str(val)))

    # Layout row
     container_layout.addWidget(label)
     container_layout.addWidget(slider, 1)  # slider takes most space
     container_layout.addWidget(value_label)

     parent_layout.addWidget(container)
     return slider


    def get_config(self):
        """Return color adjustment settings as a dict"""
        return {
            "color_mode": "Grayscale" if self.grayscale.isChecked() else None,
            "hist_eq": self.equalize.isChecked(),
            "brightness": self.brightness_slider.value(),
            "contrast": self.contrast_slider.value(),
            "saturation": self.saturation_slider.value(),
            "hue": self.hue_slider.value(),
            "normalize": self.normalize.isChecked()
        }
