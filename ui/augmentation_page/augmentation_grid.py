# ui/augmentation_page/augmentation_grid.py
import os
import cv2
import numpy as np
from PyQt6.QtWidgets import QWidget, QGridLayout, QLabel, QVBoxLayout, QFrame, QApplication, QMessageBox
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, pyqtSignal

# Import dialogs
from .config_dialogs.flip_dialog import FlipDialog
from .config_dialogs.rotate_dialog import RotateDialog
from .config_dialogs.crop_dialog import CropDialog
from .config_dialogs.brightness_dialog import BrightnessDialog

from utils.class_manager import ClassManager
from utils.annotation_store import AnnotationStore


class AugmentationGrid(QWidget):
    """Grid of augmentation cards that open configuration dialogs."""
    cardConfigured = pyqtSignal(str, dict)   # (augmentation_name, params)

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QGridLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(15, 15, 15, 15)

        # === Base path for icons ===
        self.icon_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "assets", "icons", "augmentation")
        )

        # Augmentations dictionary → (icon, subtitle, dialog)
        self.augmentations = {
            "Flip": ("flip.png", "Horizontal / Vertical", FlipDialog),
            "Rotate": ("rotate.png", "Rotate images", RotateDialog),
            "Crop": ("crop.png", "Random cropping", CropDialog),
            "Brightness": ("brightness.png", "Adjust brightness", BrightnessDialog),
        }

        # --- Auto scale based on DPI ---
        screen = QApplication.primaryScreen()
        dpi = screen.logicalDotsPerInch() if screen else 96
        if dpi >= 144:       # HiDPI / 4K
            self.icon_size = 56
        elif dpi >= 120:     # Retina / 2K
            self.icon_size = 44
        else:                # Normal FHD
            self.icon_size = 36

        # --- Build grid of cards ---
        max_cols = 3
        row, col = 0, 0
        for name, (icon_file, subtitle, dialog_cls) in self.augmentations.items():
            card = self.create_card(name, subtitle, os.path.join(self.icon_dir, icon_file), dialog_cls)
            layout.addWidget(card, row, col)

            col += 1
            if col >= max_cols:
                col = 0
                row += 1

        self.setLayout(layout)

    # ------------------------------------------------------------------
    def create_card(self, title, subtitle, icon_path, dialog_cls):
        """Create styled clickable card for an augmentation."""
        card = QFrame()
        card.setObjectName("Card")
        card.setFixedSize(140, 120)
        card.setStyleSheet("""
            QFrame#Card {
                background-color: #1E1E2E;
                border: 1px solid #2A2A40;
                border-radius: 10px;
            }
            QFrame#Card:hover {
                border: 2px solid #5A5AFF;
                background-color: #2A2A40;
            }
            QLabel { color: white; }
        """)

        vbox = QVBoxLayout(card)
        vbox.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vbox.setSpacing(5)

        # --- icon ---
        icon = QLabel()
        if os.path.exists(icon_path):
            pix = QPixmap(icon_path)
            if not pix.isNull():
                icon.setPixmap(pix.scaled(
                    self.icon_size, self.icon_size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                ))
            else:
                icon.setText("❌")
        else:
            icon.setText("🖼")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # --- title ---
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-weight: bold; font-size: 13px;")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # --- subtitle ---
        subtitle_lbl = QLabel(subtitle)
        subtitle_lbl.setStyleSheet("font-size: 10px; color: #AAAAAA;")
        subtitle_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        vbox.addWidget(icon)
        vbox.addWidget(title_lbl)
        vbox.addWidget(subtitle_lbl)

        # ==============================================================
        # CLICK HANDLER → open the config dialog
        # ==============================================================
        def on_click(event):
            import traceback
            try:
                paths = []
                orig_img = None

                # --- 1️⃣ Find available image paths ---
                # Prefer sandbox from preview_panel (safe copy)
                preview_panel = getattr(self, "preview_panel", None)
                if preview_panel and hasattr(preview_panel, "sandbox_dir"):
                    sandbox_dir = preview_panel.sandbox_dir
                    if sandbox_dir and os.path.exists(sandbox_dir):
                        paths = [
                            os.path.join(sandbox_dir, f)
                            for f in os.listdir(sandbox_dir)
                            if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))
                        ]
                        print(f"🧱 Found {len(paths)} sandbox images in: {sandbox_dir}")

                # fallback — use dataset from main window
                if not paths:
                    mw = getattr(self, "parent_window", None)
                    if mw and hasattr(mw, "dataset") and mw.dataset.get_image_count() > 0:
                        paths = mw.dataset.get_all_images()
                        print(f"📂 Loaded {len(paths)} images from dataset")

                if not paths:
                    QMessageBox.warning(self, "No Dataset", "⚠️ Please import or create a dataset first.")
                    return

                # --- 2️⃣ Get currently visible preview image ---
                if preview_panel and hasattr(preview_panel.view, "current_pixmap") and preview_panel.view.current_pixmap:
                    qpix = preview_panel.view.current_pixmap
                    qimg = qpix.toImage().convertToFormat(4)  # QImage.Format_RGBA8888
                    width, height = qimg.width(), qimg.height()
                    ptr = qimg.bits()
                    ptr.setsize(height * width * 4)
                    arr = np.frombuffer(ptr, np.uint8).reshape((height, width, 4))
                    orig_img = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
                    print("✅ Loaded current preview image for dialog")

                # --- 3️⃣ Fallback: first path ---
                if orig_img is None and paths:
                    orig_img = cv2.imread(paths[0])
                    print(f"📸 Fallback → loaded {paths[0]}")

                if orig_img is None:
                    QMessageBox.warning(self, "No Image", "⚠️ Could not load any image to open dialog.")
                    print("⚠️ No image available to open dialog.")
                    return

                # --- 4️⃣ Open dialog ---
                mw = getattr(self, "parent_window", None)
                annotation_store = getattr(mw, "annotation_store", None)
                class_manager = getattr(mw, "class_manager", None)

                dlg = dialog_cls(
                    orig_img=orig_img,
                    parent=self,
                    image_paths=paths,
                    annotation_store=annotation_store,
                    class_manager=class_manager
                )

                print(f"🚀 Opening {title} dialog with {len(paths)} images")

                if dlg.exec():
                    params = dlg.get_params()
                    self.cardConfigured.emit(title, params)
                    print(f"✅ {title} configured with params: {params}")

            except Exception as e:
                print("❌ Error while opening dialog:", e)
                print(traceback.format_exc())

        card.mousePressEvent = on_click
        return card
