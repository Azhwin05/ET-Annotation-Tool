from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPen, QBrush, QColor
from PyQt6.QtWidgets import QGraphicsScene, QGraphicsEllipseItem, QMessageBox

class CircleTool:
    """
    Circle/Ellipse drawing tool.
    - Click and drag to draw an ellipse.
    - Release to finalize.
    """

    def __init__(self, scene: QGraphicsScene, get_active_class, get_class_color, on_finalize):
        self.scene = scene
        self.get_active_class = get_active_class
        self.get_class_color = get_class_color
        self.on_finalize = on_finalize
        self._active = False
        self.start_point = None
        self.temp_item = None
        self.is_drawing = False

    def activate(self):
        self._active = True
        self.is_drawing = False
        self.temp_item = None

    def deactivate(self):
        self._active = False
        self.is_drawing = False
        if self.temp_item:
            self.scene.removeItem(self.temp_item)
            self.temp_item = None

    def is_active(self) -> bool:
        return self._active

    def mouse_press(self, scene_pos, button) -> bool:
        if not self._active:
            return False

        if button == Qt.MouseButton.LeftButton:
            label = self.get_active_class()
            if not label:
                QMessageBox.warning(None, "No Class Selected", "Please select a class first.")
                return True

            self.start_point = scene_pos
            self.is_drawing = True
            
            color = self.get_class_color(label)
            self.temp_item = QGraphicsEllipseItem(
                QRectF(scene_pos, scene_pos)
            )
            self.temp_item.setPen(QPen(color, 2))
            self.scene.addItem(self.temp_item)
            return True
            
        return False

    def mouse_move(self, scene_pos) -> bool:
        if self._active and self.is_drawing and self.temp_item:
            rect = QRectF(self.start_point, scene_pos).normalized()
            self.temp_item.setRect(rect)
            return True
        return False

    def mouse_release(self, scene_pos, button) -> bool:
        if self._active and self.is_drawing and button == Qt.MouseButton.LeftButton:
            self.is_drawing = False
            
            if not self.temp_item:
                return True

            rect = self.temp_item.rect()
            if rect.width() < 5 or rect.height() < 5:
                # Too small, ignore
                self.scene.removeItem(self.temp_item)
                self.temp_item = None
                return True

            label = self.get_active_class()
            color = self.get_class_color(label)

            # Create box data
            box = {
                "label": label,
                "color": color.name(),
                "x": rect.x(),
                "y": rect.y(),
                "w": rect.width(),
                "h": rect.height(),
                "shape": "circle", # ✅ Identify as circle
                "polygon": [] # No polygon points
            }

            # Remove temp item (redraw_box will handle the permanent one)
            self.scene.removeItem(self.temp_item)
            self.temp_item = None

            # Callback
            self.on_finalize(box)
            return True
            
        return False
