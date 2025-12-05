# ui/augmentation_page/image_viewer_dialog.py
import cv2
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt

class ImageViewerDialog(QDialog):
    def __init__(self, cv_img, title="Image Viewer", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(1000, 700)  # Large window

        layout = QVBoxLayout(self)

        self.view = QGraphicsView()
        self.scene = QGraphicsScene(self)
        self.view.setScene(self.scene)

        pix = self.cv2_to_qpixmap(cv_img)
        item = QGraphicsPixmapItem(pix)
        self.scene.addItem(item)

        # Enable zoom & pan
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        layout.addWidget(self.view)

    def cv2_to_qpixmap(self, cv_img):
        rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(qimg)
