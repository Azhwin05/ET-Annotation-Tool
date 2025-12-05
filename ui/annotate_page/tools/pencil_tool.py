from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPen, QPolygonF, QBrush, QColor
from PyQt6.QtWidgets import QGraphicsScene, QMessageBox, QGraphicsLineItem

class PencilTool:
    """
    Freehand polygon tool (backend).
    - activate()/deactivate()
    - mouse_press(scene_pos, button)  # Left to add points, Right to finish
    - Requires:
        scene: QGraphicsScene
        get_active_class: () -> str|None
        get_class_color: (label:str) -> QColor
        on_finalize: (box:dict) -> None
    """

    def __init__(self, scene: QGraphicsScene, get_active_class, get_class_color, on_finalize):
        self.scene = scene
        self.get_active_class = get_active_class
        self.get_class_color = get_class_color
        self.on_finalize = on_finalize
        self._active = False
        self.points: list[QPointF] = []
        self.temp_lines = []  # ✅ Track temp lines
        self.temp_line = None
        self.fresh_start = True  # ensures first click after finalize starts a new polygon
        self.is_drawing = False  # ✅ track if we’re currently drawing

    def _reset_state(self):
        """Completely reset tool state so no old lines remain."""
        print("✏️ PencilTool: _reset_state started")
        self.points.clear()
        if self.temp_line:
            print("✏️ PencilTool: Removing temp_line")
            try:
                self.scene.removeItem(self.temp_line)
            except RuntimeError:
                pass
            self.temp_line = None
        
        # Clear all temp lines
        print(f"✏️ PencilTool: Removing {len(self.temp_lines)} temp lines")
        for i, line in enumerate(self.temp_lines):
            try:
                if line.scene() == self.scene:
                    self.scene.removeItem(line)
            except RuntimeError:
                print(f"✏️ PencilTool: Failed to remove line {i} (RuntimeError)")
            except Exception as e:
                print(f"✏️ PencilTool: Failed to remove line {i} ({e})")
        self.temp_lines.clear()
        
        self.is_drawing = False
        print("✏️ PencilTool: _reset_state finished")

    def activate(self):
        self._active = True
        self._reset_state()
        self.fresh_start = True

    def deactivate(self):
        self._active = False
        self._reset_state()
        self.fresh_start = True

    def is_active(self) -> bool:
        return self._active

    def mouse_press(self, scene_pos, button) -> bool:
        if not self._active:
            return False

        # --- Left Click: Add polygon points ---
        if button == Qt.MouseButton.LeftButton:
            # First left click after finalize must ALWAYS start a new polygon
            if self.fresh_start:
                self._reset_state()  # safety: clear any carry-over
                self.fresh_start = False
                self.points.append(scene_pos)
                self.is_drawing = True  # ✅ drawing started
                return True

            label = self.get_active_class() or ""
            color = self.get_class_color(label)
            if self.points:
                last = self.points[-1]
                # draw preview line between last point and this one
                line_item = self.scene.addLine(
                    last.x(), last.y(),
                    scene_pos.x(), scene_pos.y(),
                    QPen(color, 3)  # thicker preview line
                )
                self.temp_lines.append(line_item)  # ✅ Track it
            self.points.append(scene_pos)
            self.is_drawing = True  # ✅ still drawing
            return True

        # --- Right Click: Finalize polygon ---
        if button == Qt.MouseButton.RightButton:
            print("✏️ PencilTool: Right click detected")
            if not self.points:
                print("✏️ PencilTool: No points, ignoring")
                return True

            label = self.get_active_class()
            if not label:
                QMessageBox.warning(None, "No Class Selected", "Please select a class first.")
                return True

            color = self.get_class_color(label)
            poly = QPolygonF(self.points)

            # 1) Draw polygon outline
            print("✏️ PencilTool: Drawing outline")
            pen_poly = QPen(color, 3)
            self.scene.addPolygon(poly, pen_poly, QBrush(Qt.BrushStyle.NoBrush))

            # 2) Draw bounding box
            print("✏️ PencilTool: Drawing bbox")
            br: QRectF = poly.boundingRect()
            pen_box = QPen(QColor("green"), 4)
            self.scene.addRect(br, pen_box)

            # 3) Emit finalized box dict
            min_x = min(p.x() for p in self.points)
            max_x = max(p.x() for p in self.points)
            min_y = min(p.y() for p in self.points)
            max_y = max(p.y() for p in self.points)

            box = {
                "label": label,
                "color": color.name(),
                "x": min_x,
                "y": min_y,
                "w": max_x - min_x,
                "h": max_y - min_y,
                "polygon": [(p.x(), p.y()) for p in self.points]
            }

            # ✅ HARD RESET: clear everything so next polygon starts fresh
            print("✏️ PencilTool: Resetting state")
            self._reset_state()
            self.points = []
            self.fresh_start = True
            self.is_drawing = False  # ✅ stop drawing

            # also clear any preview lines that were left behind
            print("✏️ PencilTool: Cleaning up stray items")
            try:
                items = self.scene.items()
                for item in items:
                    if isinstance(item, QGraphicsLineItem):
                        if not hasattr(item, "box_data"):       # only delete temp, not real boxes
                            # Double check it's not part of a group
                            if item.group() is None:
                                try:
                                    self.scene.removeItem(item)
                                except RuntimeError:
                                    pass
            except Exception as e:
                print(f"✏️ PencilTool: Cleanup error: {e}")
            
            # Callback to AnnotatePage (DO THIS LAST to avoid conflicts with cleanup)
            print("✏️ PencilTool: Calling on_finalize")
            self.on_finalize(box)
            print("✏️ PencilTool: Returned from on_finalize")

            print("✏️ PencilTool: Right click handled successfully")
            return True

        return False

    def remove_last_point(self):
        """Remove the last added point from the current polygon."""
        if not self.points:
            return

        # Remove last point
        self.points.pop()

        # Remove the last temporary line from scene
        if self.temp_lines:
            line = self.temp_lines.pop()
            self.scene.removeItem(line)
        
        # If no points left, reset drawing state
        if not self.points:
            self.is_drawing = False
            self.fresh_start = True

