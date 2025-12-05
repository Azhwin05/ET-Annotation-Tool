# ui/augmentation_page/config_dialogs/rotate_dialog.py
from PyQt6.QtWidgets import QComboBox, QLabel, QHBoxLayout
from .base_aug_dialog import BaseAugDialog
import cv2

class RotateDialog(BaseAugDialog):
    def __init__(self, orig_img=None, parent=None, image_paths=None,
                 annotation_store=None, class_manager=None):
        super().__init__(orig_img, "Rotate", parent,
                         image_paths=image_paths,
                         annotation_store=annotation_store,
                         class_manager=class_manager)


        # === Controls ===
        control_layout = QHBoxLayout()

        self.angle_label = QLabel("Rotation Angle:")
        self.angle_box = QComboBox()
        self.angle_box.addItems(["15", "30", "45", "90", "180"])
        self.angle_box.setCurrentIndex(0)

        control_layout.addWidget(self.angle_label)
        control_layout.addWidget(self.angle_box)

        self.controls_layout.addLayout(control_layout)

        # Connect selection to preview
        self.angle_box.currentIndexChanged.connect(self.update_preview)

    def get_params(self):
        return {"angle": int(self.angle_box.currentText())}
    def accept(self):
     params = self.get_params()
    # you can add validation if needed
     self.done(1)   # ✅ closes with "Accepted"

    def update_preview(self):
        angle = int(self.angle_box.currentText())
        (h, w) = self.orig_img.shape[:2]
        center = (w // 2, h // 2)

        # Rotate the image, keep bbox fixed
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(self.orig_img, M, (w, h))

        # Show new rotated image inside same bbox space
        self.show_preview(rotated)
