from PyQt6.QtWidgets import QCheckBox, QMessageBox
from .base_aug_dialog import BaseAugDialog
import cv2


class FlipDialog(BaseAugDialog):
    def __init__(self, orig_img=None, parent=None,
                 image_paths=None, annotation_store=None, class_manager=None):
        super().__init__(orig_img, "Flip", parent,
                         image_paths=image_paths,
                         annotation_store=annotation_store,
                         class_manager=class_manager)

        # === Controls ===
        self.h_flip = QCheckBox("Horizontal Flip")
        self.v_flip = QCheckBox("Vertical Flip")
        self.controls_layout.addWidget(self.h_flip)
        self.controls_layout.addWidget(self.v_flip)

        # === Image handling ===
        self.image_paths = image_paths or []
        self.current_index = 0
        self.current_image = orig_img
        self.original_image = orig_img.copy() if orig_img is not None else None

        # === Events ===
        self.h_flip.stateChanged.connect(self.update_preview)
        self.v_flip.stateChanged.connect(self.update_preview)
        self.prev_btn.clicked.connect(self.show_prev)
        self.next_btn.clicked.connect(self.show_next)

        print(f"🧩 FlipDialog opened — orig_img={'✅' if orig_img is not None else '❌ None'}, "
              f"{len(self.image_paths)} paths found.")

        # Initialize first preview
        if self.original_image is not None:
            self.update_preview()
        elif self.image_paths:
            self.load_image(0)
        else:
            print("⚠️ FlipDialog → no images to load.")

    # ------------------------------------------------------------------
    def get_params(self):
        return {
            "horizontal": self.h_flip.isChecked(),
            "vertical": self.v_flip.isChecked()
        }

    # ------------------------------------------------------------------
    def update_preview(self):
        """Instantly update right-side (After) panel."""
        if self.original_image is None:
            print("⚠️ No image loaded for Flip preview.")
            return

        orig = self.original_image.copy()
        horiz = self.h_flip.isChecked()
        vert = self.v_flip.isChecked()

        if horiz and vert:
            flipped = cv2.flip(orig, -1)
        elif horiz:
            flipped = cv2.flip(orig, 1)
        elif vert:
            flipped = cv2.flip(orig, 0)
        else:
            flipped = orig

        self.show_preview(flipped, keep_before=True)
        print(f"🔄 Flip preview updated (horiz={horiz}, vert={vert})")

    # ------------------------------------------------------------------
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
    def get_augmented_image(self, img):
        horiz = self.h_flip.isChecked()
        vert = self.v_flip.isChecked()
        if horiz and vert:
            return cv2.flip(img, -1)
        elif horiz:
            return cv2.flip(img, 1)
        elif vert:
            return cv2.flip(img, 0)
        return img

    # ------------------------------------------------------------------
    def accept(self):
        if not self.h_flip.isChecked() and not self.v_flip.isChecked():
            QMessageBox.warning(self, "No Flip Selected",
                                 "Please select Horizontal or Vertical flip.")
            return
        self.done(1)
