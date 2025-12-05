from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QPushButton, QFileDialog, QDialog,
    QVBoxLayout, QMenu, QMessageBox
)
from PyQt6.QtGui import QPixmap, QAction
from PyQt6.QtCore import Qt
import os, tempfile, shutil, json


class DatasetSelector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.image_paths = []       # store sandboxed image paths
        self.sandbox_root = None    # temp folder

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(12)

        dataset_text = QLabel("Dataset")
        dataset_text.setStyleSheet("font-size: 14px; font-weight: 500; color: #DDDDDD;")

        # --- Import Button with Dropdown ---
        self.import_btn = QPushButton("Import Dataset")
        self.import_btn.setFixedWidth(200)
        self.import_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E1E2E;
                border: 1px solid #2A2A40;
                border-radius: 6px;
                padding: 6px 10px;
                color: white;
                font-size: 13px;
                text-align: left;
            }
            QPushButton:hover {
                border: 1px solid #5A5AFF;
                background-color: #2A2A40;
            }
        """)

        # --- Dropdown menu options ---
        menu = QMenu(self)
        action_images = QAction("Import Images", self)
        action_folder = QAction("Import Folder", self)
        menu.addAction(action_images)
        menu.addAction(action_folder)
        self.import_btn.setMenu(menu)

        action_images.triggered.connect(self.import_images)
        action_folder.triggered.connect(self.import_folder)

        layout.addWidget(dataset_text)
        layout.addWidget(self.import_btn)
        layout.addStretch()
        self.setLayout(layout)

    # --------------------------------------------------------------
    # Helper: Create sandbox dataset copy
    # --------------------------------------------------------------
    def _sandbox_copy(self, paths):
        """Create a sandbox dataset copy and redirect paths there."""
        if self.sandbox_root and os.path.exists(self.sandbox_root):
            shutil.rmtree(self.sandbox_root, ignore_errors=True)
        self.sandbox_root = tempfile.mkdtemp(prefix="dataset_sandbox_")

        copied = 0
        for p in paths:
            try:
                fname = os.path.basename(p)
                shutil.copy2(p, os.path.join(self.sandbox_root, fname))
                copied += 1
            except Exception as e:
                print(f"⚠️ Failed to copy {p}: {e}")

        self.image_paths = [
            os.path.join(self.sandbox_root, os.path.basename(p)) for p in paths
        ]
        print(f"🧱 Dataset sandbox created at: {self.sandbox_root} ({copied} images)")

    # --------------------------------------------------------------
    # Import multiple images
    # --------------------------------------------------------------
    def import_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Images", "", "Images (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        if files:
            self._sandbox_copy(files)
            self.show_preview_dialog()

    # --------------------------------------------------------------
    # Import entire folder (recursive search + auto JSON detection)
    # --------------------------------------------------------------
    def import_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if not folder:
            return

        supported_exts = [".png", ".jpg", ".jpeg", ".bmp", ".tiff"]
        files = []

        # ✅ Recursively search all subfolders (safe copy + raw dataset friendly)
        for root, _, fs in os.walk(folder):
            for f in fs:
                if os.path.splitext(f)[1].lower() in supported_exts:
                    files.append(os.path.join(root, f))

        if not files:
            QMessageBox.warning(
                self,
                "No Images Found",
                f"⚠️ No valid image files found in:\n{folder}\n\n"
                "Make sure this folder contains .jpg, .png, or .bmp files.",
            )
            return

        print(f"📦 Found {len(files)} images in {folder}")
        self._sandbox_copy(files)
        self.show_preview_dialog()

        # 🔍 Try to auto-load annotation JSON if exists nearby
        self._try_autoload_annotations(folder)

    # --------------------------------------------------------------
    # Try auto-load annotation JSON (et_annotations.json / autosave)
    # --------------------------------------------------------------
    def _try_autoload_annotations(self, folder):
        candidates = [
            os.path.join(folder, "et_annotations.json"),
            os.path.join(folder, "et.annotation.json"),
            os.path.join(folder, "annotations", "et_annotations.json"),
            os.path.join(folder, "annotations", "et.annotation.json"),
            os.path.join(folder, "autosave_annotations.json"),
            os.path.join(folder, "pipelines", "autosave", "autosave_annotations.json"),
        ]

        found = None
        for path in candidates:
            if os.path.exists(path):
                found = path
                break

        if not found:
            print("⚠️ No annotation JSON found automatically.")
            return

        try:
            with open(found, "r", encoding="utf-8") as f:
                data = json.load(f)
            # ✅ Inject into preview panel if available
            if (
                self.parent_window
                and hasattr(self.parent_window, "preview_panel")
                and self.parent_window.preview_panel
            ):
                self.parent_window.preview_panel.annotation_data = data
                self.parent_window.preview_panel.annotation_json_path = found

            QMessageBox.information(
                self,
                "Annotation JSON Auto-Loaded",
                f"✅ Detected and loaded annotation file:\n{found}\n\n"
                "Bounding boxes will appear correctly in Augmentation Preview.",
            )
            print(f"📄 Loaded annotation JSON automatically: {found}")

        except Exception as e:
            QMessageBox.warning(
                self, "Load Error", f"⚠️ Failed to load annotation JSON: {e}"
            )

    # --------------------------------------------------------------
    # Popup preview dialog
    # --------------------------------------------------------------
    def show_preview_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Imported Images Preview")
        dlg.resize(800, 600)

        layout = QVBoxLayout(dlg)
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.preview_label, stretch=1)

        nav_layout = QHBoxLayout()
        prev_btn = QPushButton("⬅ Previous")
        next_btn = QPushButton("Next ➡")
        nav_layout.addWidget(prev_btn)
        nav_layout.addWidget(next_btn)
        layout.addLayout(nav_layout)

        self.current_index = 0

        def update_preview():
            if not self.image_paths:
                return
            path = self.image_paths[self.current_index]
            pixmap = QPixmap(path).scaled(
                700, 500,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.preview_label.setPixmap(pixmap)
            dlg.setWindowTitle(
                f"Imported Images Preview - {self.current_index + 1}/{len(self.image_paths)}"
            )

        prev_btn.clicked.connect(
            lambda: setattr(self, "current_index", max(0, self.current_index - 1)) or update_preview()
        )
        next_btn.clicked.connect(
            lambda: setattr(self, "current_index", min(len(self.image_paths) - 1, self.current_index + 1)) or update_preview()
        )

        update_preview()
        dlg.exec()

    # --------------------------------------------------------------
    # Cleanup sandbox on close (optional)
    # --------------------------------------------------------------
    def closeEvent(self, event):
        if self.sandbox_root and os.path.exists(self.sandbox_root):
            shutil.rmtree(self.sandbox_root, ignore_errors=True)
            print(f"🧹 Deleted sandbox dataset: {self.sandbox_root}")
        event.accept()
