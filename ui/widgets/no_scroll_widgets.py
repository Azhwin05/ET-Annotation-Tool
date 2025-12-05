from PyQt6.QtWidgets import QSpinBox, QComboBox, QSlider
from PyQt6.QtCore import Qt

class NoScrollSpinBox(QSpinBox):
    """SpinBox that ignores mouse wheel unless clicked (focus by click)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)  # ✅ only focus by click

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()

class NoScrollComboBox(QComboBox):
    """ComboBox that ignores mouse wheel unless clicked."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()

class NoScrollSlider(QSlider):
    """Slider that ignores mouse wheel unless clicked."""
    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()
