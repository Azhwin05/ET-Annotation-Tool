# ui/augmentation_page/config_dialogs/brightness_dialog.py
from PyQt6.QtWidgets import QSlider, QLabel
from PyQt6.QtCore import Qt
from .base_aug_dialog import BaseAugDialog
import cv2


class BrightnessDialog(BaseAugDialog):
    def __init__(self, orig_img=None, parent=None, image_paths=None,
                 annotation_store=None, class_manager=None):
        super().__init__(orig_img, "Brightness", parent,
                         image_paths=image_paths,
                         annotation_store=annotation_store,
                         class_manager=class_manager)


        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(-100, 100)
        self.slider.setValue(0)
        self.controls_layout.addWidget(QLabel("Brightness"))
        self.controls_layout.addWidget(self.slider)

        self.slider.valueChanged.connect(self.update_preview)

    def get_params(self):
        return {"brightness": self.slider.value()}
    

    def update_preview(self):
        val = self.slider.value()
        img = cv2.convertScaleAbs(self.orig_img, alpha=1, beta=val)
        self.show_preview(img)
    def accept(self):
      params = self.get_params()
     # you can add validation if needed
      self.done(1)   # ✅ closes with "Accepted"