# ui/augmentation_page/pipeline_row.py
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton, QCheckBox
from PyQt6.QtCore import pyqtSignal

class PipelineRow(QWidget):
    removed = pyqtSignal()
    movedUp = pyqtSignal()
    movedDown = pyqtSignal()

    def __init__(self, aug_name, params, parent=None):
        super().__init__(parent)
        self.aug_name = aug_name
        self.params = params

        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 2, 5, 2)
        layout.setSpacing(10)

        # ✅ Checkbox to enable/disable
        self.toggle = QCheckBox()
        self.toggle.setChecked(True)
        layout.addWidget(self.toggle)

        # ✅ Label with pretty text
        self.label = QLabel(self.format_label())
        layout.addWidget(self.label, 1)

        # Buttons
        btn_up = QPushButton("↑")
        btn_down = QPushButton("↓")
        btn_del = QPushButton("🗑")

        btn_up.clicked.connect(self.movedUp.emit)
        btn_down.clicked.connect(self.movedDown.emit)
        btn_del.clicked.connect(self.removed.emit)

        for b in [btn_up, btn_down, btn_del]:
            b.setFixedSize(24, 24)
            b.setStyleSheet("background:#1E1E2E; color:white; border:1px solid #333;")

        layout.addWidget(btn_up)
        layout.addWidget(btn_down)
        layout.addWidget(btn_del)

    def format_label(self):
        """Turn params dict into human-readable text"""
        if not self.params:
            return self.aug_name
        formatted = []
        for k, v in self.params.items():
            if isinstance(v, float):
                v = f"{v:.2f}"
            formatted.append(f"{k}={v}")
        return f"{self.aug_name} ({', '.join(formatted)})"
