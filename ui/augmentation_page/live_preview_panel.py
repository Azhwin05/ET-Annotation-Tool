import cv2
import numpy as np
import json, os, copy, tempfile, shutil
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QHBoxLayout, QPushButton,
    QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QFrame,
    QMessageBox, QDialog
)
from PyQt6.QtGui import QPixmap, QImage, QPainter
from PyQt6.QtCore import Qt


# ==========================================================
# 🔍 Zoomable dialog viewer for augmented images (with zoom, drag, next/prev)
# ==========================================================
class ZoomPreviewDialog(QDialog):
    """Interactive zoomable dialog for augmented image browsing."""
    def __init__(self, image_paths, current_index=0, parent=None):
        super().__init__(parent)
        self.image_paths = image_paths or []
        self.current_index = current_index
        self.scale_factor = 1.0

        self.setWindowTitle("Augmented Image Viewer")
        self.setMinimumSize(1000, 700)
        self.setStyleSheet("""
            QDialog { background-color: #12121C; color: white; }
            QPushButton {
                background-color: #2E2E3E;
                color: white;
                border-radius: 6px;
                padding: 6px 14px;
            }
            QPushButton:hover { background-color: #3A3A5E; }
        """)

        # --- Graphics View ---
        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)

        # --- Navigation Buttons ---
        self.prev_btn = QPushButton("⬅ Previous")
        self.next_btn = QPushButton("Next ➡")
        self.prev_btn.clicked.connect(self.show_prev)
        self.next_btn.clicked.connect(self.show_next)

        nav = QHBoxLayout()
        nav.addWidget(self.prev_btn)
        nav.addWidget(self.next_btn)

        layout = QVBoxLayout(self)
        layout.addWidget(self.view)
        layout.addLayout(nav)

        # Load initial image
        self.load_image(self.current_index)

    # ----------------------------------------------------------
    # Image Loading + Zoom Persistence
    # ----------------------------------------------------------
    def load_image(self, index):
        if not self.image_paths:
            return
        index %= len(self.image_paths)
        self.current_index = index
        path = self.image_paths[index]

        # ✅ Load image and draw boxes from annotation JSON if available
        if hasattr(self.parent(), "annotation_data"):
            ann_data = self.parent().annotation_data
        else:
            ann_data = None

        img = cv2.imread(path)
        if img is None:
            return

        # draw boxes if annotation data exists
        if ann_data:
            file_name = os.path.basename(path).lower()
            ann_map = ann_data.get("annotations", ann_data)
            for key, entry in ann_map.items():
                if file_name in os.path.basename(key).lower():
                    boxes = entry.get("annotations", []) if isinstance(entry, dict) else entry
                    for b in boxes:
                        try:
                            x, y, w, h = int(b.get("x", 0)), int(b.get("y", 0)), int(b.get("w", 0)), int(b.get("h", 0))
                            cv2.rectangle(img, (x, y), (x + w, y + h), (255, 0, 255), 2)
                        except:
                            pass
                    break

        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        pix = QPixmap.fromImage(qimg)

        self.img_label.setPixmap(pix.scaled(
            self.width(), self.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))
        self.setWindowTitle(f"Augmented Image Viewer ({os.path.basename(path)})")

    # ----------------------------------------------------------
    # Navigation
    # ----------------------------------------------------------
    def show_prev(self):
        self.load_image(self.current_index - 1)

    def show_next(self):
        self.load_image(self.current_index + 1)

    # ----------------------------------------------------------
    # Mouse-Wheel Zoom
    # ----------------------------------------------------------
    def wheelEvent(self, event):
        zoom_in_factor, zoom_out_factor = 1.25, 0.8
        factor = zoom_in_factor if event.angleDelta().y() > 0 else zoom_out_factor
        self.view.scale(factor, factor)

    # ----------------------------------------------------------
    # Keyboard Navigation
    # ----------------------------------------------------------
    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Right:
            self.show_next()
        elif key == Qt.Key.Key_Left:
            self.show_prev()
        elif key == Qt.Key.Key_Plus:
            self.view.scale(1.25, 1.25)
        elif key == Qt.Key.Key_Minus:
            self.view.scale(0.8, 0.8)
        elif key == Qt.Key.Key_Escape:
            self.close()


# ==========================================================
# 🧩 LivePreviewPanel — main preview window inside Augmentation Studio
# ==========================================================
class LivePreviewPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_paths = []
        self.current_index = 0
        self.run_pipeline = None
        self.pipeline_panel = None
        self.annotation_data = None
        self.annotation_json_path = None

        # ✅ Create sandbox folder to safely copy dataset images
        self.sandbox_dir = tempfile.mkdtemp(prefix="aug_session_")
        print(f"🧱 Sandbox created at {self.sandbox_dir}")

        # === Layout setup ===
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        header = QLabel("🔒 Augmented Image Preview (Image + Boxes)")
        header.setStyleSheet("""
            QLabel {
                font-size: 15px;
                font-weight: bold;
                color: #5A9BFF;
                padding: 6px;
                border-bottom: 1px solid #2A2A40;
            }
        """)
        main_layout.addWidget(header)

        # --- Graphics view ---
        self.view = PreviewView(self)
        frame = QFrame()
        frame.setObjectName("PreviewFrame")
        frame.setStyleSheet("""
            QFrame#PreviewFrame {
                background-color: #12121C;
                border: 1px solid #2A2A40;
                border-radius: 8px;
            }
        """)
        vbox = QVBoxLayout(frame)
        vbox.addWidget(self.view)
        main_layout.addWidget(frame, 5)

        # --- Navigation Buttons ---
        # --- Navigation Buttons (Preview-level) ---
        nav_layout = QHBoxLayout()
        self.btn_prev = QPushButton("⬅ Previous Image")
        self.btn_next = QPushButton("Next Image ➡")
        for b in (self.btn_prev, self.btn_next):
            b.setStyleSheet("""
                QPushButton {
                    background-color: #2E2E3E;
                    color: white;
                    border-radius: 6px;
                    padding: 8px 14px;
                    font-weight: 600;
                }
                QPushButton:hover {
                    background-color: #3A3A5E;
                }
            """)
        nav_layout.addStretch()
        nav_layout.addWidget(self.btn_prev)
        nav_layout.addWidget(self.btn_next)
        nav_layout.addStretch()
        main_layout.addLayout(nav_layout)

        # ✅ Button logic — cycle through sandbox images
        self.btn_prev.clicked.connect(self.show_prev)
        self.btn_next.clicked.connect(self.show_next)

        # === Click preview to open zoomable viewer ===
        self.view.mousePressEvent = lambda e: self.open_zoom_viewer()


    # ----------------------------------------------------------
    # Sandbox Preparation
    # ----------------------------------------------------------
    def prepare_sandbox(self, dataset_paths):
        """Copy dataset images into sandbox for safe augmentation."""
        for path in dataset_paths:
            if not os.path.isfile(path):
                continue
            if path.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff")):
                fname = os.path.basename(path)
                shutil.copy2(path, os.path.join(self.sandbox_dir, fname))
        print("✅ Dataset copied to sandbox safely.")

        self.image_paths = [
            os.path.join(self.sandbox_dir, f)
            for f in os.listdir(self.sandbox_dir)
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))
        ]

    # ----------------------------------------------------------
    # Utility Functions
    # ----------------------------------------------------------
    def cv2_to_qpixmap(self, cv_img):
        if cv_img is None:
            return QPixmap()
        rgb_img = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_img.shape
        qimg = QImage(rgb_img.data, w, h, ch * w, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(qimg)

    def draw_boxes(self, img, boxes):
        vis = img.copy()
        if not boxes:
            return vis
        for b in boxes:
            try:
                x, y, w, h = int(b.get("x", 0)), int(b.get("y", 0)), int(b.get("w", 0)), int(b.get("h", 0))
                color = (255, 0, 255)
                label = b.get("label", "")
                cv2.rectangle(vis, (x, y), (x + w, y + h), color, 2)
                if label:
                    cv2.putText(vis, label, (x + 5, max(20, y - 5)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            except Exception as e:
                print(f"⚠️ Box draw error: {e}")
        return vis

    def load_boxes(self, image_path):
        if not self.annotation_data:
            return []
        file_name = os.path.basename(image_path).lower()
        ann_map = self.annotation_data.get("annotations", self.annotation_data)
        for key, entry in ann_map.items():
            if file_name in os.path.basename(key).lower():
                return entry.get("annotations", []) if isinstance(entry, dict) else entry
        return []

    # ----------------------------------------------------------
    # Show Augmented Image (from Sandbox)
    # ----------------------------------------------------------
    def show_images_with_pipeline(self, image_path):
        """Run augmentations on sandbox copy and show preview."""
        from utils.augmentation_utils import augment_image_and_boxes

        if not os.path.exists(image_path) or not self.pipeline_panel:
            print("⚠️ Image path missing or pipeline not found.")
            return

        file_name = os.path.basename(image_path)
        sandbox_path = os.path.join(self.sandbox_dir, file_name)
        if not os.path.exists(sandbox_path):
            shutil.copy2(image_path, sandbox_path)

        orig_img = cv2.imread(sandbox_path)
        if orig_img is None:
            print(f"⚠️ Could not read: {sandbox_path}")
            return

        aug_img = copy.deepcopy(orig_img)
        aug_boxes = copy.deepcopy(self.load_boxes(image_path))

        # Apply pipeline steps
        for name, params, enabled in self.pipeline_panel.get_pipeline():
            if not enabled:
                continue
            from utils.augmentation_utils import augment_image_and_boxes
            if name == "Flip":
                horiz = params.get("horizontal", False)
                vert = params.get("vertical", False)

                if horiz and vert:
                    aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "flip_both")
                elif horiz:
                    aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "flip_horizontal")
                elif vert:
                    aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "flip_vertical")

            elif name == "Rotate":
                aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "rotate_custom", params.get("angle", 15))
            elif name == "Scale":
                aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "scale", params.get("scale", 1.2))
            elif name == "Crop":
                aug_img, aug_boxes = augment_image_and_boxes(
                    aug_img, aug_boxes, "crop",
                    {"h_percent": params.get("h_percent", 80),
                     "v_percent": params.get("v_percent", 80)})
            elif name == "Brightness":
                aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "brightness", params.get("brightness", 0))

        aug_with_boxes = self.draw_boxes(aug_img, aug_boxes)
        pixmap = self.cv2_to_qpixmap(aug_with_boxes)

        self.view.scene().clear()
        item = QGraphicsPixmapItem(pixmap)
        self.view.scene().addItem(item)
        self.view.fitInView(item, Qt.AspectRatioMode.KeepAspectRatio)
        self.view.current_pixmap = pixmap
        self.view.viewport().update()

        print(f"✅ Sandbox preview displayed for {file_name}")

    # ----------------------------------------------------------
    # Navigation
    # ----------------------------------------------------------
    def show_prev(self):
        if not self.image_paths:
            return
        self.current_index = (self.current_index - 1) % len(self.image_paths)
        self.show_images_with_pipeline(self.image_paths[self.current_index])

    def show_next(self):
        if not self.image_paths:
            return
        self.current_index = (self.current_index + 1) % len(self.image_paths)
        self.show_images_with_pipeline(self.image_paths[self.current_index])

    # ----------------------------------------------------------
    # Zoom Viewer
    # ----------------------------------------------------------
    def open_zoom_viewer(self):
        """Open zoomable dialog for augmented results."""
        if not os.path.exists(self.sandbox_dir):
            QMessageBox.warning(self, "No Images", "⚠️ No augmented images to show.")
            return
        images = [os.path.join(self.sandbox_dir, f)
                  for f in os.listdir(self.sandbox_dir)
                  if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))]
        if not images:
            QMessageBox.warning(self, "Empty", "⚠️ Sandbox has no images yet.")
            return
        dlg = ZoomPreviewDialog(images, self.current_index, self)
        dlg.exec()

    # ----------------------------------------------------------
    # Cleanup
    # ----------------------------------------------------------
    def closeEvent(self, event):
        if hasattr(self, "sandbox_dir") and os.path.exists(self.sandbox_dir):
            shutil.rmtree(self.sandbox_dir, ignore_errors=True)
            print(f"🧹 Sandbox deleted: {self.sandbox_dir}")
        event.accept()


# ==========================================================
# 🎨 QGraphicsView subclass with zoom and drag
# ==========================================================
class PreviewView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.current_pixmap = None

    def show_single(self, pixmap):
        self.scene().clear()
        item = QGraphicsPixmapItem(pixmap)
        self.scene().addItem(item)
        self.fitInView(item, Qt.AspectRatioMode.KeepAspectRatio)
        self.current_pixmap = pixmap

    def wheelEvent(self, event):
        zoom_in, zoom_out = 1.25, 0.8
        factor = zoom_in if event.angleDelta().y() > 0 else zoom_out
        self.scale(factor, factor)
