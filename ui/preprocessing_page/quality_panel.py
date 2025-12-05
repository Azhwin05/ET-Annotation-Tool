from PyQt6.QtWidgets import QWidget, QVBoxLayout, QCheckBox
from PyQt6.QtCore import Qt

class QualityPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        # --- Options ---
        self.denoise = QCheckBox("Apply denoise filter (Gaussian/Median)")
        self.denoise.setStyleSheet("color: #CCCCCC; font-size: 13px;")
        layout.addWidget(self.denoise)

        self.sharpen = QCheckBox("Sharpen edges")
        self.sharpen.setStyleSheet("color: #CCCCCC; font-size: 13px;")
        layout.addWidget(self.sharpen)

        

        # Stretch at bottom
        layout.addStretch(1)

    # ---------------------------
    # Config getter
    # ---------------------------
    def get_config(self):
        """Return quality cleanup settings as a dict"""
        return {
            "denoise": self.denoise.isChecked(),
            "sharpen": self.sharpen.isChecked(),
           
        }
