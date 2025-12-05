import cv2
import numpy as np
import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMessageBox
)
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt


class BaseAugDialog(QDialog):
    def __init__(self, orig_img=None, title="Augmentation", parent=None,
                 image_paths=None, annotation_store=None, class_manager=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(800, 500)

        # === Dataset paths ===
        self.image_paths = image_paths if image_paths else []
        self.annotation_store = annotation_store
        self.class_manager = class_manager
        self.current_index = 0

        # === If no dataset, use provided orig_img or dummy image ===
        if orig_img is None and not self.image_paths:
            orig_img = np.random.randint(0, 255, (320, 480, 3), dtype=np.uint8)
        if orig_img is not None:
            self.orig_img = orig_img
        elif self.image_paths:
            self.orig_img = cv2.imread(self.image_paths[0])
        else:
            self.orig_img = np.zeros((240, 320, 3), dtype=np.uint8)

        # === Store originals ===
        self.current_image = self.orig_img.copy()
        self.original_image = self.orig_img.copy()

        # === Style ===
        self.setStyleSheet("""
            QDialog { background-color: #12121C; color: white; font-family: 'Segoe UI'; }
            QLabel { color: white; }
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                padding: 6px 14px;
            }
            QPushButton:hover { background-color: #3A3A5E; }
            QPushButton:pressed { background-color: #1A1A24; }
        """)

        layout = QVBoxLayout(self)

        # === Preview Section (Before | After) ===
        preview_layout = QHBoxLayout()
        self.before_label = QLabel("Before")
        self.after_label = QLabel("After")
        for lbl in (self.before_label, self.after_label):
            lbl.setFixedSize(360, 260)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("background:#1E1E2E; border:1px solid #2A2A40; border-radius:8px;")
        preview_layout.addWidget(self.before_label)
        preview_layout.addWidget(self.after_label)
        layout.addLayout(preview_layout)

        # === Controls placeholder (for child dialogs) ===
        self.controls_layout = QVBoxLayout()
        layout.addLayout(self.controls_layout)

        # === Navigation Buttons ===
        nav_layout = QHBoxLayout()
        self.prev_btn = QPushButton("⬅ Previous")
        self.next_btn = QPushButton("Next ➡")
        nav_layout.addWidget(self.prev_btn)
        nav_layout.addWidget(self.next_btn)
        layout.addLayout(nav_layout)

        self.prev_btn.clicked.connect(self.show_prev)
        self.next_btn.clicked.connect(self.show_next)

        # === Apply Buttons ===
        apply_layout = QHBoxLayout()
        self.apply_all_btn = QPushButton("Apply to All")
        self.apply_pipeline_btn = QPushButton("Add to Pipeline")
        self.cancel_btn = QPushButton("Cancel")

        apply_layout.addWidget(self.apply_all_btn)
        apply_layout.addWidget(self.apply_pipeline_btn)
        apply_layout.addWidget(self.cancel_btn)
        layout.addLayout(apply_layout)

        self.apply_pipeline_btn.clicked.connect(self.accept)
        self.apply_all_btn.clicked.connect(self.apply_all)
        self.cancel_btn.clicked.connect(self.reject)

        # === Initial images ===
        self.set_before(self.orig_img)
        self.show_preview(self.orig_img)

    # ------------------------------------------------------------------
    # Utility functions
    # ------------------------------------------------------------------
    def set_before(self, img):
        self.before_label.setPixmap(self._cv2_to_pixmap(img))

    def show_preview(self, img, keep_before=False):
        """Show After image; optionally preserve Before image."""
        if not keep_before:
            self.set_before(self.orig_img)
        self.after_label.setPixmap(self._cv2_to_pixmap(img))

    def _cv2_to_pixmap(self, img):
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(qimg).scaled(
            360, 260,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def load_image(self, index):
        if not self.image_paths:
            return
        path = self.image_paths[index]
        img = cv2.imread(path)
        if img is None:
            return
        self.orig_img = img
        self.current_image = img.copy()
        self.original_image = img.copy()
        self.set_before(img)
        self.update_preview()

    def show_prev(self):
        if not self.image_paths:
            return
        self.current_index = (self.current_index - 1) % len(self.image_paths)
        self.load_image(self.current_index)

    def show_next(self):
        if not self.image_paths:
            return
        self.current_index = (self.current_index + 1) % len(self.image_paths)
        self.load_image(self.current_index)

    # ------------------------------------------------------------------
    # Apply Functions
    # ------------------------------------------------------------------
    def apply_current(self):
        """Apply augmentation to the current image and refresh preview."""
        if not self.image_paths:
            QMessageBox.information(self, "No Images", "No dataset images loaded.")
            return

        path = self.image_paths[self.current_index]
        img = self.get_augmented_image(self.orig_img)

        if img is not None:
            cv2.imwrite(path, img)
            self.orig_img = img
            self.set_before(img)
            self.update_preview()
            QMessageBox.information(self, "Applied",
                                    f"Applied augmentation to {os.path.basename(path)} and saved.")

    def apply_all(self):
        if not self.image_paths:
            QMessageBox.information(self, "No Images", "No dataset images loaded.")
            return

        updated_annotations = {}

        for path in self.image_paths:
            img = cv2.imread(path)
            if img is None:
                continue

            aug = self.get_augmented_image(img)

            # === update bounding boxes ===
            boxes = []
            if self.annotation_store:
                boxes = self.annotation_store.get_image_annotations(path)
            if boxes:
                aug_img, new_boxes = self.parent().parent().preview_panel.run_pipeline(aug, boxes, path)
            else:
                aug_img, new_boxes = aug, []

            cv2.imwrite(path, aug_img)

            # ✅ store updated annotations
            updated_annotations[os.path.basename(path)] = {"annotations": new_boxes}

        # === save updated annotation JSON ===
        if self.annotation_store:
            ann_path = os.path.join(os.getcwd(), "safe_copies", "updated_annotations.json")
            import json
            with open(ann_path, "w", encoding="utf-8") as f:
                json.dump(updated_annotations, f, indent=2)
            print(f"💾 Updated annotations saved → {ann_path}")

        QMessageBox.information(self, "Applied", f"Applied augmentation to ALL {len(self.image_paths)} images and updated boxes.")

    # ------------------------------------------------------------------
    # Abstract (implemented by child dialogs)
    # ------------------------------------------------------------------
    def update_preview(self):
        self.show_preview(self.orig_img)

    def get_augmented_image(self, img):
        return img
