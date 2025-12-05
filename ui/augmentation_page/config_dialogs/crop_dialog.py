# ui/augmentation_page/config_dialogs/crop_dialog.py
from PyQt6.QtWidgets import QLabel, QSlider, QCheckBox, QVBoxLayout
from PyQt6.QtCore import Qt
from .base_aug_dialog import BaseAugDialog
import cv2, numpy as np, random

# ui/augmentation_page/config_dialogs/crop_dialog.py
from PyQt6.QtWidgets import QLabel, QSlider, QCheckBox, QVBoxLayout
from PyQt6.QtCore import Qt
from .base_aug_dialog import BaseAugDialog
import cv2, numpy as np, random


class CropDialog(BaseAugDialog):
    def __init__(self, orig_img=None, parent=None, image_paths=None,
                 annotation_store=None, class_manager=None):
        super().__init__(orig_img, "Crop", parent,
                         image_paths=image_paths,
                         annotation_store=annotation_store,
                         class_manager=class_manager)
 

        # === Controls ===
        self.random_crop = QCheckBox("Enable Random Crop")
        self.controls_layout.addWidget(self.random_crop)

        # Horizontal crop %
        self.h_slider = QSlider(Qt.Orientation.Horizontal)
        self.h_slider.setRange(50, 100)   # crop between 50% and full width
        self.h_slider.setValue(90)
        self.controls_layout.addWidget(QLabel("Horizontal Crop %"))
        self.controls_layout.addWidget(self.h_slider)

        # Vertical crop %
        self.v_slider = QSlider(Qt.Orientation.Horizontal)
        self.v_slider.setRange(50, 100)   # crop between 50% and full height
        self.v_slider.setValue(90)
        self.controls_layout.addWidget(QLabel("Vertical Crop %"))
        self.controls_layout.addWidget(self.v_slider)

        # Events
        self.h_slider.valueChanged.connect(self.update_preview)
        self.v_slider.valueChanged.connect(self.update_preview)
        self.random_crop.stateChanged.connect(self.update_preview)

        self.update_preview()

    def get_params(self):
        return {
            "random": self.random_crop.isChecked(),
            "h_percent": self.h_slider.value(),
            "v_percent": self.v_slider.value()
        }

    def update_preview(self):
        h, w = self.orig_img.shape[:2]

        # User-defined percentages
        crop_w = int(w * (self.h_slider.value() / 100))
        crop_h = int(h * (self.v_slider.value() / 100))

        if self.random_crop.isChecked():
            # random offsets within remaining margins
            x = random.randint(0, w - crop_w) if w > crop_w else 0
            y = random.randint(0, h - crop_h) if h > crop_h else 0
        else:
            # center crop
            x = (w - crop_w) // 2
            y = (h - crop_h) // 2

        cropped = self.orig_img[y:y + crop_h, x:x + crop_w]

        # === TODO: Update bounding boxes here ===
        # If you pass annotations into this dialog,
        # you'd need to clip them within the crop window.
        # Example (pseudo):
        # for box in bboxes:
        #   box.x_min = max(box.x_min - x, 0)
        #   box.x_max = min(box.x_max - x, crop_w)
        #   box.y_min = max(box.y_min - y, 0)
        #   box.y_max = min(box.y_max - y, crop_h)
        #   if box becomes invalid -> drop it.

        self.show_preview(cropped)

 

        # === Controls ===
        self.random_crop = QCheckBox("Enable Random Crop")
        self.controls_layout.addWidget(self.random_crop)

        # Horizontal crop %
        self.h_slider = QSlider(Qt.Orientation.Horizontal)
        self.h_slider.setRange(50, 100)   # crop between 50% and full width
        self.h_slider.setValue(90)
        self.controls_layout.addWidget(QLabel("Horizontal Crop %"))
        self.controls_layout.addWidget(self.h_slider)

        # Vertical crop %
        self.v_slider = QSlider(Qt.Orientation.Horizontal)
        self.v_slider.setRange(50, 100)   # crop between 50% and full height
        self.v_slider.setValue(90)
        self.controls_layout.addWidget(QLabel("Vertical Crop %"))
        self.controls_layout.addWidget(self.v_slider)

        # Events
        self.h_slider.valueChanged.connect(self.update_preview)
        self.v_slider.valueChanged.connect(self.update_preview)
        self.random_crop.stateChanged.connect(self.update_preview)

        self.update_preview()

    def get_params(self):
        return {
            "random": self.random_crop.isChecked(),
            "h_percent": self.h_slider.value(),
            "v_percent": self.v_slider.value()
        }
    

    def update_preview(self):
        h, w = self.orig_img.shape[:2]

        # User-defined percentages
        crop_w = int(w * (self.h_slider.value() / 100))
        crop_h = int(h * (self.v_slider.value() / 100))

        if self.random_crop.isChecked():
            # random offsets within remaining margins
            x = random.randint(0, w - crop_w) if w > crop_w else 0
            y = random.randint(0, h - crop_h) if h > crop_h else 0
        else:
            # center crop
            x = (w - crop_w) // 2
            y = (h - crop_h) // 2

        cropped = self.orig_img[y:y + crop_h, x:x + crop_w]

        # === TODO: Update bounding boxes here ===
        # If you pass annotations into this dialog,
        # you'd need to clip them within the crop window.
        # Example (pseudo):
        # for box in bboxes:
        #   box.x_min = max(box.x_min - x, 0)
        #   box.x_max = min(box.x_max - x, crop_w)
        #   box.y_min = max(box.y_min - y, 0)
        #   box.y_max = min(box.y_max - y, crop_h)
        #   if box becomes invalid -> drop it.

        self.show_preview(cropped)
    def accept(self):
      params = self.get_params()
     # you can add validation if needed
      self.done(1)   # ✅ closes with "Accepted"