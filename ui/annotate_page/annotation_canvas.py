from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QPixmap, QColor, QPen
from PyQt6.QtCore import Qt, QRect

# ✅ Added: we’ll push undoable actions to the global history you pass in
from utils.history_manager import Action


class AnnotationCanvas(QWidget):
    def __init__(self, history_manager, class_manager, parent=None):
        super().__init__(parent)
        self.history_manager = history_manager
        self.class_manager = class_manager
        self.image_pixmap = None
        self.current_tool = "pencil"

        # Store annotations: list of dicts
        self.annotations = []
        self.next_id = 1  # counter for unique IDs

        # Minimum size and dark background
        self.setMinimumSize(800, 600)
        self.setStyleSheet("background-color: #1E1E2E; border: 1px solid #3A3A5C;")

    def load_image(self, image_path: str):
        """Load and display an image into the canvas."""
        self.image_pixmap = QPixmap(image_path)
        self.update()

    def set_tool(self, tool_name: str):
        """Switch the active drawing tool."""
        self.current_tool = tool_name

    def get_current_tool(self) -> str:
        """Return the currently selected tool."""
        return self.current_tool

    # -----------------------------
    # Annotation Handling (existing)
    # -----------------------------
    def add_annotation(self, class_name: str, bbox: tuple):
        """
        Add a new annotation.
        bbox = (x, y, w, h)
        """
        annotation = {
            "id": str(self.next_id),
            "class": class_name,
            "class_id": self.class_manager.get_class_id(class_name),
            "bbox": list(map(int, bbox)),  # [x, y, w, h]
        }
        self.next_id += 1
        self.annotations.append(annotation)
        self.update()
        return annotation

    def add_annotation_from_data(self, annotation_data: dict):
        """Add an annotation from saved data."""
        self.annotations.append(annotation_data)
        self.update()

    def remove_annotation(self, annotation_id: str):
        """Remove an annotation by ID."""
        self.annotations = [a for a in self.annotations if a["id"] != annotation_id]
        self.update()

    def get_annotations(self):
        """Return all annotations as a list of dicts."""
        return self.annotations

    def update_annotation_label(self, old_class_name: str, new_class_name: str):
        """Update class label on canvas annotations."""
        for ann in self.annotations:
            if ann["class"] == old_class_name:
                ann["class"] = new_class_name
        self.update()

    # -----------------------------
    # ✅ NEW: Low-level mutators (NO history)
    # -----------------------------
    def _get_ann_by_id(self, annotation_id: str):
        for a in self.annotations:
            if a.get("id") == annotation_id:
                return a
        return None

    def _add_ann_mut(self, ann: dict):
        """Internal: add without pushing history."""
        # keep next_id in sync if id is numeric string greater than current
        try:
            nid = int(ann.get("id", "0"))
            if nid >= self.next_id:
                self.next_id = nid + 1
        except Exception:
            pass
        self.annotations.append(ann)
        self.update()

    def _remove_ann_mut(self, annotation_id: str):
        """Internal: remove without pushing history."""
        self.annotations = [
            a
            for a in self.annotations
            if a.get("id") == annotation_id and False or a.get("id") != annotation_id
        ]
        self.update()

    def _update_bbox_mut(self, annotation_id: str, bbox):
        """Internal: update bbox without pushing history."""
        ann = self._get_ann_by_id(annotation_id)
        if ann:
            ann["bbox"] = list(map(int, bbox))
            self.update()

    def _update_label_mut(self, annotation_id: str, class_name: str):
        """Internal: update label without pushing history."""
        ann = self._get_ann_by_id(annotation_id)
        if ann:
            ann["class"] = class_name
            ann["class_id"] = self.class_manager.get_class_id(class_name)
            self.update()

    # -----------------------------
    # ✅ NEW: Public UNDOABLE operations
    #    (Use these from your tools / page logic)
    # -----------------------------
    def add_annotation_undoable(self, class_name: str, bbox: tuple):
        """Create a new annotation and push to history as one undoable step."""
        ann = {
            "id": str(self.next_id),
            "class": class_name,
            "class_id": self.class_manager.get_class_id(class_name),
            "bbox": list(map(int, bbox)),
        }

        def _do():
            self._add_ann_mut(ann)

        def _undo():
            self._remove_ann_mut(ann["id"])

        self.history_manager.push(
            Action(
                description=f"Add annotation ({class_name})", do=_do, undo=_undo, cost=1
            )
        )

    def remove_annotation_undoable(self, annotation_id: str):
        """Remove an annotation by id with undo/redo support."""
        ann = self._get_ann_by_id(annotation_id)
        if not ann:
            return

        snapshot = ann.copy()

        def _do():
            self._remove_ann_mut(annotation_id)

        def _undo():
            self._add_ann_mut(snapshot)

        self.history_manager.push(
            Action(description="Delete annotation", do=_do, undo=_undo, cost=1)
        )

    def move_annotation_undoable(self, annotation_id: str, new_bbox):
        """Move/resize an annotation with undo/redo support."""
        ann = self._get_ann_by_id(annotation_id)
        if not ann:
            return
        before_bbox = list(ann["bbox"])
        after_bbox = list(map(int, new_bbox))

        def _do():
            self._update_bbox_mut(annotation_id, after_bbox)

        def _undo():
            self._update_bbox_mut(annotation_id, before_bbox)

        self.history_manager.push(
            Action(description="Move/resize annotation", do=_do, undo=_undo, cost=1)
        )

    def set_annotation_label_undoable(self, annotation_id: str, new_class_name: str):
        """Change a single annotation's label with undo/redo support."""
        ann = self._get_ann_by_id(annotation_id)
        if not ann:
            return
        old_name = ann["class"]
        old_id = ann["class_id"]
        new_id = self.class_manager.get_class_id(new_class_name)

        def _do():
            self._update_label_mut(annotation_id, new_class_name)

        def _undo():
            # restore old
            a = self._get_ann_by_id(annotation_id)
            if a:
                a["class"] = old_name
                a["class_id"] = old_id
                self.update()

        self.history_manager.push(
            Action(
                description=f"Change label → {new_class_name}",
                do=_do,
                undo=_undo,
                cost=1,
            )
        )

    # -----------------------------
    # Painting
    # -----------------------------
    def paintEvent(self, event):
        """Custom paint method for rendering the image and annotations."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#1E1E2E"))

        if self.image_pixmap:
            # Center the image in the canvas
            # Scale image to fit canvas while keeping aspect ratio
            scaled = self.image_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)

            # Draw annotations (boxes + labels)
            pen = QPen(QColor("yellow"), 2)
            painter.setPen(pen)
            for ann in self.annotations:
                bx, by, bw, bh = ann["bbox"]
                painter.drawRect(QRect(bx, by, bw, bh))
                painter.drawText(bx, by - 5, ann["class"])
