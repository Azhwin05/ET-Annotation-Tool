# ui/widgets/toast.py
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect
from PyQt6.QtGui import QFont, QPainter, QColor
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout


class Toast(QWidget):
    def __init__(self, text: str, parent: QWidget, duration_ms: int = 2200):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )

        self.label = QLabel(text, self)
        self.label.setWordWrap(True)
        self.label.setStyleSheet("QLabel { color: white; font-size: 12px; }")
        f = QFont()
        f.setBold(True)
        self.label.setFont(f)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.addWidget(self.label)

        self._fade_in = QPropertyAnimation(self, b"windowOpacity", duration=160)
        self._fade_in.setStartValue(0.0)
        self._fade_in.setEndValue(1.0)
        self._fade_in.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._fade_out = QPropertyAnimation(self, b"windowOpacity", duration=220)
        self._fade_out.setStartValue(1.0)
        self._fade_out.setEndValue(0.0)
        self._fade_out.setEasingCurve(QEasingCurve.Type.InCubic)
        self._fade_out.finished.connect(self.close)

        QTimer.singleShot(duration_ms, self._fade_out.start)
        self.setWindowOpacity(0.0)
        self._fade_in.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(20, 20, 32, 230))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(self.rect(), 10, 10)


class ToastManager:
    def __init__(self, parent: QWidget):
        self.parent = parent
        self._active: list[Toast] = []
        self.margin = 16
        self.spacing = 8
        self.max_width = 340

    def show(self, text: str, duration_ms: int = 2200):
        toast = Toast(text, self.parent, duration_ms)
        toast.setFixedWidth(self.max_width)
        toast.adjustSize()
        self._active.append(toast)
        self._reflow()
        toast.show()
        toast.destroyed.connect(lambda *_: self._cleanup(toast))

    def show_toast(self, text: str, duration_ms: int = 2200):
        """Alias for backward compatibility"""
        self.show(text, duration_ms)

    def _cleanup(self, toast: Toast):
        if toast in self._active:
            self._active.remove(toast)
            self._reflow()

    def _reflow(self):
        try:
            if not self.parent:
                return
            x_right = self.parent.width() - self.margin
            y = self.parent.height() - self.margin
            for toast in reversed(self._active):  # newest at bottom
                toast.adjustSize()
                g = toast.geometry()
                g.moveRight(x_right)
                g.moveBottom(y)
                toast.setGeometry(g)
                y -= g.height() + self.spacing
        except RuntimeError:
            pass  # Parent already deleted
