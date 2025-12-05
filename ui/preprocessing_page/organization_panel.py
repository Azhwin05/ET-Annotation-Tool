from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QHBoxLayout
from ui.widgets.no_scroll_widgets import NoScrollSpinBox

class OrganizationPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        # Rename scheme
        rename_label = QLabel("Rename scheme (prefix + numbering):")
        rename_label.setStyleSheet("color: #AAAAAA; font-size: 12px;")
        layout.addWidget(rename_label)

        self.rename_input = QLineEdit("img_")
        self.rename_input.setStyleSheet("""
            QLineEdit {
                background-color: #2E2E3E;
                color: white;
                border: 1px solid #5A5AFF;
                border-radius: 5px;
                padding: 6px;
            }
        """)
        layout.addWidget(self.rename_input)

        

    # ---------------------------
    # Config getter
    # ---------------------------
    def get_config(self):
        """Return dataset organization settings as a dict"""
        return {
            "rename_prefix": self.rename_input.text(),
            "train_ratio": self.train_spin.value() / 100.0,
            "val_ratio": self.val_spin.value() / 100.0,
            "test_ratio": self.test_spin.value() / 100.0
        }
