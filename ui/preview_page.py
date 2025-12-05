from PyQt6.QtWidgets import QWidget, QGraphicsView, QGraphicsScene, QVBoxLayout
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
import main_window


class PreviewPage(QWidget):
    def __init__(self, dataset):
        super().__init__()
        self.dataset = dataset
        self.current_index = 0  # ✅ Properly defined inside __init__

        layout = QVBoxLayout(self)
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Enable zoom & drag
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        layout.addWidget(self.view)

    def load_image(self, image_path):
        """Load and display an image in the preview page."""
        self.scene.clear()
        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            self.scene.addPixmap(pixmap)
            self.view.fitInView(self.scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def add_annotation(self, annotation):
        annotation_id = self._add_to_scene(annotation)
        self.main_window.history.add_action("add_annotation", {"annotation": annotation, "annotation_id": annotation_id})

    def remove_annotation(self, annotation_id):
        annotation = self._get_annotation_by_id(annotation_id)
        if annotation:
            self._remove_from_scene(annotation_id)
            self.main_window.history.add_action("delete_annotation", {"annotation": annotation, "annotation_id": annotation_id})

    def move_annotation(self, annotation_id, new_pos):
        annotation = self._get_annotation_by_id(annotation_id)
        if annotation:
            old_pos = annotation.pos()
            annotation.setPos(new_pos)
            self.main_window.history.add_action("move_annotation", {"annotation_id": annotation_id, "old_pos": old_pos, "new_pos": new_pos})
