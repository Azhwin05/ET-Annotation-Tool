# ui/augmentation_page/pipeline_panel.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QScrollArea, QFrame
from .pipeline_row import PipelineRow


class PipelinePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header = QLabel("Pipeline")
        header.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #5A9BFF;
                padding: 6px;
                border-bottom: 1px solid #2A2A40;
            }
        """)
        main_layout.addWidget(header)

        # Scroll area for steps
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        container = QWidget()
        self.steps_layout = QVBoxLayout(container)
        self.steps_layout.setContentsMargins(10, 10, 10, 10)
        self.steps_layout.setSpacing(10)
        scroll.setWidget(container)

        main_layout.addWidget(scroll, 1)
        self.steps = []

    def add_step(self, aug_name, params="default"):
        row = PipelineRow(aug_name, params)
        row.setObjectName("PipelineRow")
        row.setStyleSheet("""
            QFrame#PipelineRow {
                background-color: #1E1E2E;
                border: 1px solid #2A2A40;
                border-radius: 8px;
                padding: 6px;
            }
        """)
        row.removed.connect(lambda: self.remove_step(row))
        row.movedUp.connect(lambda: self.move_step(row, -1))
        row.movedDown.connect(lambda: self.move_step(row, 1))
        self.steps_layout.addWidget(row)
        self.steps.append(row)

    def remove_step(self, row):
        if row in self.steps:
            self.steps.remove(row)
            row.setParent(None)

    def move_step(self, row, direction):
        idx = self.steps.index(row)
        new_idx = idx + direction
        if 0 <= new_idx < len(self.steps):
            self.steps[idx], self.steps[new_idx] = self.steps[new_idx], self.steps[idx]
            self.steps_layout.insertWidget(new_idx, row)

    def get_pipeline(self):
        return [(r.aug_name, r.params, r.toggle.isChecked()) for r in self.steps]
