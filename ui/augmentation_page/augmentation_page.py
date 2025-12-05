from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QSplitter, QHBoxLayout,
    QFrame, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
import cv2, os, json
import cv2, os, json
# ✅ Always lock working directory to project root so augmentations never save in dataset folders
#os.chdir(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from PyQt6.QtWidgets import QScrollArea

from .dataset_selector import DatasetSelector
from .augmentation_grid import AugmentationGrid
from .pipeline_panel import PipelinePanel
from .live_preview_panel import LivePreviewPanel
from .run_export_panel import RunExportPanel
from utils.transform_annotations import (
    flip_annotations,
    rotate_annotations,
    crop_annotations,
    scale_annotations
)
from utils.annotation_store import AnnotationStore
from PyQt6.QtWidgets import QApplication
from utils.augmentation_utils import augment_image_and_boxes
from PyQt6.QtWidgets import QSizePolicy
class AugmentationPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent 
        import tempfile, shutil

        # ✅ Create a full replica dataset folder for safe augmentation
        self.aug_dataset_dir = None
        if self.parent_window and hasattr(self.parent_window, "dataset"):
            dataset_root = getattr(self.parent_window.dataset, "dataset_dir", None)
            if dataset_root and os.path.exists(dataset_root):
                # make temp sandbox project
                sandbox_root = tempfile.mkdtemp(prefix="aug_dataset_copy_")
                replica_path = os.path.join(sandbox_root, os.path.basename(dataset_root))
                shutil.copytree(dataset_root, replica_path, dirs_exist_ok=True)
                self.aug_dataset_dir = replica_path
                print(f"🧱 Augmentation dataset replica created at: {self.aug_dataset_dir}")

                # copy et.annotation.json if present
                et_path = os.path.join(dataset_root, "annotations", "et.annotation.json")
                if os.path.exists(et_path):
                    ann_dest = os.path.join(self.aug_dataset_dir, "annotations")
                    os.makedirs(ann_dest, exist_ok=True)
                    shutil.copy2(et_path, os.path.join(ann_dest, "et.annotation.json"))
                    print("📦 Copied annotation JSON into replica.")

         # keep reference to MainWindow (for dataset)
        os.makedirs("datasets/previews", exist_ok=True)

        # === Global Style ===
        self.setStyleSheet("""
            QWidget {
                background-color: #12121C;
                color: white;
                font-family: 'Segoe UI', sans-serif;
            }
            QLabel {
                color: white;
            }
            QFrame#Card {
                background-color: #1E1E2E;
                border: 1px solid #2A2A40;
                border-radius: 10px;
                padding: 10px;
            }
            QFrame#Card:hover {
                border: 2px solid #5A5AFF;
                background-color: #2A2A40;
            }
            QSplitter::handle {
                background-color: #2E2E3E;
                width: 2px;
            }
        """)

        # === Main Layout ===
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # === Title ===
        title_layout = QHBoxLayout()

        title = QLabel("Augmentation Studio")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                margin: 10px 0;
    }
""")

# --- Help Button (top-right) ---
        self.btn_help = QPushButton("❓")
        self.btn_help.setFixedSize(40, 40)
        self.btn_help.setToolTip("Help: How to use Augmentation Studio")
        self.btn_help.setStyleSheet("""
    QPushButton {
        background-color: #5A5AFF;
        color: white;
        font-weight: bold;
        border-radius: 8px;
        font-size: 16px;
    }
    QPushButton:hover { background-color: #7A7AFF; }
""")
        self.btn_help.clicked.connect(self.show_help_augmentation)

# Add to layout
        title_layout.addWidget(title)
        title_layout.addStretch(1)
        title_layout.addWidget(self.btn_help)
        main_layout.addLayout(title_layout)
        # === 🧩 Create Safe Copy Button ===
        self.create_copy_btn = QPushButton("🧩 Create Safe Copy")
        self.create_copy_btn.setToolTip("Make a safe duplicate of your dataset (images + et.annotation.json)")
        self.create_copy_btn.setStyleSheet("""
            QPushButton {
                background-color: #2E2E3E;
                color: white;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                font-weight: bold;
                padding: 8px 16px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #3A3A5C; }
        """)
        self.create_copy_btn.clicked.connect(self.create_safe_copy)
        main_layout.addWidget(self.create_copy_btn)

        
        # === Dataset Selector ===
        self.dataset_selector = DatasetSelector(self)
        main_layout.addWidget(self.dataset_selector)

        # === Splitter: Augmentation Grid | Pipeline + Preview ===
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Augmentation Grid
        # Left: Augmentation Grid
        self.aug_grid = AugmentationGrid()
        # ✅ Provide both AugmentationPage and MainWindow links so dialogs always open
        self.aug_grid.augmentation_page = self
        self.aug_grid.parent_window = self.parent_window  # gives access to dataset and preview
        

        self.aug_grid.setMinimumWidth(320)
        splitter.addWidget(self.aug_grid)

        # Right Side → Pipeline (top) + Live Preview (bottom)
        right_frame = QFrame()
        right_layout = QVBoxLayout(right_frame)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(15)

        # --- Pipeline Section ---
        pipeline_label = QLabel("⚙️ Pipeline Builder")
        pipeline_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 5px;")
        right_layout.addWidget(pipeline_label)

        self.pipeline_panel = PipelinePanel()
        self.pipeline_panel.setMinimumHeight(220)
        right_layout.addWidget(self.pipeline_panel, 3)

        # --- Preview Section ---
        preview_label = QLabel("👁 Preview")
        preview_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-top: 15px; margin-bottom: 5px;")
        right_layout.addWidget(preview_label)

        self.preview_panel = LivePreviewPanel()
        self.aug_grid.image_paths = self.preview_panel.image_paths

        self.preview_panel.pipeline_panel = self.pipeline_panel  # ✅ link pipeline panel

        self.preview_panel.setMinimumHeight(300)
        right_layout.addWidget(self.preview_panel, 4)
        # Link preview panel to augmentation grid (after initialization)
        self.aug_grid.preview_panel = self.preview_panel

        splitter.addWidget(right_frame)
        splitter.setSizes([400, 800])  # left smaller, right larger

        main_layout.addWidget(splitter, 1)

        # === Sticky Bottom Bar ===
        action_bar = QFrame()
        action_bar.setObjectName("ActionBar")
        action_bar.setStyleSheet("""
            QFrame#ActionBar {
                background-color: #1A1A24;
                border-top: 1px solid #2E2E3E;
            }
        """)
        action_layout = QHBoxLayout(action_bar)
        action_layout.setContentsMargins(20, 10, 20, 10)
        action_layout.setSpacing(20)
        # --- Load Annotation JSON button ---
        self.load_json_btn = QPushButton("📂 Load Annotation JSON")
        self.load_json_btn.setToolTip("Load bounding box annotations (et.annotation.json or autosave.json)")
        self.load_json_btn.setStyleSheet("""
            QPushButton {
                background-color: #2E2E3E;
                color: white;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                font-weight: bold;
                padding: 8px 16px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #3A3A5C; }
        """)
        action_layout.addWidget(self.load_json_btn)

        self.load_json_btn.clicked.connect(self.load_annotation_json)

        # Buttons
        self.export_panel = RunExportPanel()
        action_layout.addStretch()
        action_layout.addWidget(self.export_panel.run_btn)  # ✅ keep only Run Augmentation

# --- Save Pipeline button ---
        self.save_pipeline_btn = QPushButton("💾 Save Pipeline")
        self.save_pipeline_btn.setToolTip("Save augmentation pipeline as JSON")

# Style it like Export Dataset (blue, bold, bigger)
        self.save_pipeline_btn.setStyleSheet("""
            QPushButton {
                background-color: #007BFF;
                color: white;
                font-weight: bold;
                font-size: 14px;
                padding: 10px 20px;
                border-radius: 6px;
    }
            QPushButton:hover {
                background-color: #0056b3;
    }
""")

        action_layout.addWidget(self.save_pipeline_btn)
        self.save_pipeline_btn.clicked.connect(self.save_pipeline)


        # === Wrap the entire page inside a scrollable area ===
        # === Wrap only the upper content (grid, pipeline, preview) inside scroll ===
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #12121C;
            }
            QScrollBar:vertical {
                width: 10px;
                background: #1E1E2E;
            }
            QScrollBar::handle:vertical {
                background: #5A5AFF;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background: #7A7AFF;
            }
        """)

        # Move only the main content (without bottom bar) into a container
        content_container = QWidget()
        content_container.setLayout(main_layout)
        scroll_area.setWidget(content_container)

        # --- Create outer layout ---
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # Add scrollable content first
        outer_layout.addWidget(scroll_area, 1)

        # ✅ Keep the bottom bar (Load JSON / Run Aug / Save Pipeline) sticky
        outer_layout.addWidget(action_bar, 0)

        self.setLayout(outer_layout)


        
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(720)

        # === Connect signals ===
        self.aug_grid.cardConfigured.connect(
            lambda name, params: self.pipeline_panel.add_step(name, params)
        )
        self.export_panel.run_btn.clicked.connect(self.preview_sample)
        self.export_panel.run_btn.clicked.connect(self.refresh_aug_grid_paths)  # ✅ new line

        self.export_panel.run_btn.clicked.connect(self.refresh_aug_grid_paths)  # ✅ new line

        # ✅ Copy dataset images into sandbox for safe augmentation
        if self.parent_window and hasattr(self.parent_window, "dataset"):
            if self.parent_window.dataset.get_image_count() > 0:
                file_paths = [
                    self.parent_window.dataset.get_image(i)
                    for i in range(self.parent_window.dataset.get_image_count())
                ]
                self.preview_panel.prepare_sandbox(file_paths)
                print(f"🧱 Sandbox prepared with {len(file_paths)} dataset images.")

        # If dataset available, load a sample image
        if self.parent_window and hasattr(self.parent_window, "dataset"):
            if self.parent_window.dataset.get_image_count() > 0:
                # ✅ Safely show sample image from sandbox, not original dataset
                if self.parent_window and hasattr(self.parent_window, "dataset"):
                    if self.parent_window.dataset.get_image_count() > 0:
                        first_image = self.parent_window.dataset.get_image(0)
                        fname = os.path.basename(first_image)
                        sandbox_img_path = os.path.join(self.preview_panel.sandbox_dir, fname)
                        if os.path.exists(sandbox_img_path):
                            img = cv2.imread(sandbox_img_path)
                            if img is not None:
                                pixmap = self.preview_panel.cv2_to_qpixmap(img)
                                self.preview_panel.view.show_single(pixmap)
                                print(f"👁 Displayed sandbox image: {sandbox_img_path}")


    # ------------------------------------------------------------------
    # Run pipeline on a single image (preview only)
    # ------------------------------------------------------------------
    

    from utils.augmentation_utils import augment_image_and_boxes

    def run_pipeline(self, img, annotations=None, image_path=None):
        """
        Run the configured augmentation pipeline on both image and annotations.
        Applies geometry-aware operations (flip, rotate, scale, crop, brightness).
        This function NEVER modifies original images or autosave data.
        """
        import copy

        # ✅ Always work on deep copies — ensures Annotate tab images are untouched
        aug_img = img.copy()
        aug_boxes = copy.deepcopy(annotations) if annotations else []

        # --- Apply augmentations safely ---
        for name, params, enabled in self.pipeline_panel.get_pipeline():
            if not enabled:
                continue

            if name == "Flip":
             horiz = params.get("horizontal", False)
             vert = params.get("vertical", False)

             if horiz and vert:
                # Flip both horizontally and vertically (180°)
                aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "flip_both")
             elif horiz:
                aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "flip_horizontal")
             elif vert:
                aug_img, aug_boxes = augment_image_and_boxes(aug_img, aug_boxes, "flip_vertical")


             elif name == "Rotate":
                angle = params.get("angle", 15)
                aug_img, aug_boxes = augment_image_and_boxes(
                    aug_img, aug_boxes, "rotate_custom", angle
                )

             elif name == "Scale":
                factor = params.get("scale", 1.2)
                aug_img, aug_boxes = augment_image_and_boxes(
                    aug_img, aug_boxes, "scale", factor
                )

             elif name == "Crop":
                aug_img, aug_boxes = augment_image_and_boxes(
                    aug_img,
                    aug_boxes,
                    "crop",
                    {"h_percent": params.get("h_percent", 80), "v_percent": params.get("v_percent", 80)},
                )

             elif name == "Brightness":
                brightness = params.get("brightness", 0)
                aug_img, aug_boxes = augment_image_and_boxes(
                    aug_img, aug_boxes, "brightness", brightness
                )

        # --- Return safely even if no augmentations applied ---
        return aug_img, aug_boxes



    # ------------------------------------------------------------------
    # Preview a sample image with pipeline applied
    # ------------------------------------------------------------------
    def preview_sample(self):
        print(f"📁 Current working directory (for safety): {os.getcwd()}")

        """Run full augmentation preview using LivePreviewPanel with current pipeline."""
        if not self.parent_window or self.parent_window.dataset.get_image_count() == 0:
            QMessageBox.warning(self, "No Dataset", "⚠️ Please select a dataset first.")
            return

        # Take first image in dataset for preview
                # ✅ Use first image from the replica dataset instead of original
        # ✅ Always prefer SAFE COPY if available
        safe_dir = getattr(self, "current_safe_copy_path", None)
        if safe_dir and os.path.exists(safe_dir):
            # pick first image inside safe copy
            images = [f for f in os.listdir(safe_dir)
                    if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))]
            if not images:
                QMessageBox.warning(self, "No Images", f"No image files found in safe copy:\n{safe_dir}")
                return
            image_path = os.path.join(safe_dir, images[0])
            print(f"🧩 Using SAFE COPY image for preview: {image_path}")
        # ✅ Always prefer SAFE COPY for preview
        safe_dir = getattr(self, "current_safe_copy_path", None)
        if safe_dir and os.path.exists(safe_dir):
            images = [f for f in os.listdir(safe_dir)
                    if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))]
            if not images:
                QMessageBox.warning(self, "No Images", f"No image files found in safe copy:\n{safe_dir}")
                return
            image_path = os.path.join(safe_dir, images[0])
            print(f"🧩 Using SAFE COPY image for preview: {image_path}")

        elif self.aug_dataset_dir and os.path.exists(self.aug_dataset_dir):
            images = [f for f in os.listdir(self.aug_dataset_dir)
                    if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))]
            if not images:
                QMessageBox.warning(self, "No Images", f"No image files in aug dataset dir:\n{self.aug_dataset_dir}")
                return
            image_path = os.path.join(self.aug_dataset_dir, images[0])
            print(f"🧱 Using aug_dataset_dir image: {image_path}")
        else:
            QMessageBox.warning(self, "No Dataset", "⚠️ Please select or create a dataset first.")
            return



            

        # ✅ Link pipeline so preview reflects all transformations dynamically
        self.preview_panel.pipeline_panel = self.pipeline_panel

        # ✅ Run new visual preview method
        self.preview_panel.show_images_with_pipeline(image_path)

        QMessageBox.information(
            self,
            "Preview Updated",
            "✅ Augmented preview generated dynamically!\n"
            "You can view both Before (left) and After (right) images below.\n"
            "The Annotate tab remains untouched."
        )




    def show_help_augmentation(self):
        """Display updated help instructions for Augmentation Studio"""
        QMessageBox.information(
            self,
            "Augmentation Studio Help",
            "<h3>Augmentation Studio Guide</h3>"
            "<p><b>Available Features:</b></p>"
            "<p>"
            "&nbsp;&nbsp;• <b>Flip:</b> Mirror images horizontally or vertically.<br>"
            "&nbsp;&nbsp;• <b>Rotate:</b> Rotate images by a specific angle.<br>"
            "&nbsp;&nbsp;• <b>Scale:</b> Zoom in/out of images.<br>"
            "&nbsp;&nbsp;• <b>Crop:</b> Randomly crop parts of the image.<br>"
            "&nbsp;&nbsp;• <b>Brightness:</b> Adjust image brightness."
            "</p>"
            "<p><b>How to Use (Step-by-Step):</b></p>"
            "<p>"
            "<b>1. Create Safe Copy (Recommended)</b><br>"
            "Click 'Create Safe Copy' to duplicate your dataset. This protects your original data.<br><br>"
            "<b>2. Load Annotations</b><br>"
            "Click 'Load Annotation JSON' to import your bounding boxes (usually from the safe copy folder).<br><br>"
            "<b>3. Build Pipeline</b><br>"
            "Select a transformation (e.g., Flip) from the grid, configure settings, and click 'Add'. Repeat for multiple effects.<br><br>"
            "<b>4. Preview & Run</b><br>"
            "Click 'Run Augmentation' to see the effects on your images immediately.<br><br>"
            "<b>5. Save Pipeline</b><br>"
            "Click 'Save Pipeline' to save your configuration for future use."
            "</p>"
            "<p><b>Tip:</b> Use the 'Safe Copy' feature to experiment freely without risking your original dataset!</p>"
        )


    # ------------------------------------------------------------------
    # Save Pipeline Config (JSON only)
    # ------------------------------------------------------------------
    def save_pipeline(self):
        """Save augmentation pipeline metadata (no image modifications)."""
        try:
            save_dir = os.path.join("pipelines", "augmentation")
            os.makedirs(save_dir, exist_ok=True)

            version_number = len([f for f in os.listdir(save_dir) if f.endswith(".json")]) + 1

            base_version = (
                self.dataset_selector.combo.currentText()
                if self.dataset_selector and hasattr(self.dataset_selector, "combo")
                else "Unknown"
            )

            augmentations = [
                {"type": name, "params": params}
                for name, params, enabled in self.pipeline_panel.get_pipeline()
                if enabled
            ]

            pipeline_json = {
                "version": f"aug_v{version_number}",
                "base_version": base_version,
                "augmentations": augmentations,
                "preview_images": []  # No augmented data here
            }

            save_path = os.path.join(save_dir, f"{pipeline_json['version']}.json")
            with open(save_path, "w") as f:
                json.dump(pipeline_json, f, indent=2)

            QMessageBox.information(
                self,
                "Augmentation Pipeline Saved",
                f"✅ Saved augmentation pipeline as metadata-only file:\n{save_path}\n\n"
                f"No images or annotations were modified."
            )
        except Exception as e:
            QMessageBox.critical(self, "Save Pipeline Error", f"❌ {e}")
    def closeEvent(self, event):
        """Delete augmentation replica folder when closing."""
        import shutil
        if hasattr(self, "aug_dataset_dir") and self.aug_dataset_dir:
            shutil.rmtree(os.path.dirname(self.aug_dataset_dir), ignore_errors=True)
            print(f"🧹 Deleted augmentation replica: {self.aug_dataset_dir}")
        event.accept()
    def create_safe_copy(self):
        """Create a safe copy of the current dataset (images + annotation JSON)
        and store it inside /safe_copies/ with timestamp versioning.
        Automatically loads the copy for augmentation."""
        from PyQt6.QtWidgets import QMessageBox
        import shutil, os, json, datetime

        # ✅ Identify source dataset
        dataset = None
        if self.parent_window and hasattr(self.parent_window, "dataset"):
            dataset = self.parent_window.dataset
        if not dataset or dataset.get_image_count() == 0:
            QMessageBox.warning(self, "Dataset Missing", "⚠️ Please import or annotate a dataset first!")
            return

        # ✅ Create /safe_copies/ directory in project root
        project_root = os.getcwd()
        safe_dir = os.path.join(project_root, "safe_copies")
        os.makedirs(safe_dir, exist_ok=True)

        # ✅ Make timestamped subfolder
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        target_dir = os.path.join(safe_dir, f"safe_copy_{timestamp}")
        os.makedirs(target_dir, exist_ok=True)

        copied = 0

        # ✅ Detect dataset root (support nested /images/ folders)
        # ✅ Smart dataset root detection
        first_img = dataset.get_image(0)
        dataset_root = os.path.dirname(first_img)

        # Check if /images/ folder exists beside /annotations/
        parent_dir = os.path.dirname(dataset_root)
        images_dir = os.path.join(parent_dir, "images")

        if os.path.exists(images_dir) and any(
            f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))
            for f in os.listdir(images_dir)
        ):
            dataset_root = parent_dir
            print(f"📸 Found images folder at: {images_dir}")
        else:
            print(f"⚠️ No explicit images/ folder found, using {dataset_root}")

        # ✅ Copy all image files recursively
        all_imgs = []
        for root, _, files in os.walk(dataset_root):
            for f in files:
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff")):
                    all_imgs.append(os.path.join(root, f))

        for img_path in all_imgs:
            try:
                rel_path = os.path.relpath(img_path, dataset_root)
                dest_path = os.path.join(target_dir, rel_path)
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                shutil.copy2(img_path, dest_path)
                copied += 1
            except Exception as e:
                print(f"⚠️ Could not copy {img_path}: {e}")

        # ✅ Copy annotation JSON if available
        ann_path = None
        possible_jsons = [
            os.path.join(dataset_root, "annotations", "et_annotations.json"),
            os.path.join(dataset_root, "annotations", "et.annotation.json"),
            os.path.join("pipelines", "autosave", "autosave_annotations.json"),
            getattr(self.preview_panel, "annotation_json_path", ""),
        ]

        for candidate in possible_jsons:
            if candidate and os.path.exists(candidate):
                ann_path = os.path.join(target_dir, os.path.basename(candidate))
                shutil.copy2(candidate, ann_path)
                print(f"📦 Copied annotation JSON → {ann_path}")
                break

        # ✅ Auto-load the safe copy
        self.current_safe_copy_path = target_dir
        # 🔗 Inform AnnotationStore about latest safe copy for auto-sync
        from utils.annotation_store import AnnotationStore
        AnnotationStore.current_safe_copy_path = target_dir
        print(f"🔗 Linked safe copy to AnnotationStore → {target_dir}")

        try:
            from data.dataset_manager import DatasetManager

            new_dataset = DatasetManager()
            new_imgs = []
            for root, _, files in os.walk(target_dir):
                for f in files:
                    if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff")):
                        new_imgs.append(os.path.join(root, f))
            new_dataset.add_images(new_imgs)
            self.parent_window.dataset = new_dataset

            # ✅ Load annotation JSON into preview
            if ann_path and os.path.exists(ann_path):
                with open(ann_path, "r", encoding="utf-8") as f:
                    self.preview_panel.annotation_data = json.load(f)
                self.preview_panel.annotation_json_path = ann_path
                print(f"✅ Auto-loaded annotation JSON from {ann_path}")

            print(f"✅ Auto-loaded safe copy dataset with {len(new_imgs)} images.")
        except Exception as e:
            print(f"⚠️ Failed to auto-load safe copy dataset: {e}")

        # ✅ Success message
        QMessageBox.information(
            self,
            "✅ Safe Copy Created",
            f"Copied {copied} images successfully (including subfolders) to:\n{target_dir}\n\n"
            f"{'Annotation JSON copied ✅' if ann_path else '⚠️ No annotation JSON found.'}\n\n"
            f"The safe copy has been automatically loaded for augmentation.\n\n"
            f"📁 All copies are stored inside:\n{safe_dir}",
        )

        print(f"✅ Safe copy ready and stored at {target_dir}")

    def refresh_aug_grid_paths(self):
        """Re-sync the AugmentationGrid image paths after augmentation run."""
        if hasattr(self, "preview_panel") and hasattr(self.preview_panel, "sandbox_dir"):
            sandbox_dir = self.preview_panel.sandbox_dir
            if os.path.exists(sandbox_dir):
                self.aug_grid.image_paths = [
                    os.path.join(sandbox_dir, f)
                    for f in os.listdir(sandbox_dir)
                    if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))
                ]
                print(f"🔄 AugGrid paths refreshed with {len(self.aug_grid.image_paths)} images from sandbox.")

    def load_annotation_json(self):
        """Let user select annotation JSON (et.annotation.json or autosave.json)."""
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        import json, os

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Annotation JSON",
            "",
            "JSON Files (*.json)"
        )

        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # ✅ store it globally so LivePreviewPanel can access it
            self.preview_panel.annotation_data = data
            self.preview_panel.annotation_json_path = file_path

            QMessageBox.information(
                self,
                "Annotations Loaded",
                f"✅ Loaded annotations from:\n{file_path}\n\n"
                "You can now preview augmentations with bounding boxes."
            )
            print(f"📦 Annotation JSON loaded: {file_path} ({len(data)} entries)")
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"❌ Failed to load JSON: {e}")

    def refresh_aug_grid_paths(self):
        """Re-link the augmentation grid with the latest sandbox images after a run."""
        try:
            if not hasattr(self, "preview_panel") or not os.path.exists(self.preview_panel.sandbox_dir):
                print("⚠️ No sandbox directory found to refresh AugGrid.")
                return

            sandbox_dir = self.preview_panel.sandbox_dir
            image_files = [
                os.path.join(sandbox_dir, f)
                for f in os.listdir(sandbox_dir)
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff"))
            ]

            if not image_files:
                print("⚠️ No images found inside sandbox to refresh grid.")
                return

            # ✅ Update grid reference
            self.aug_grid.image_paths = image_files

            # ✅ Also update Flip/Rotate dialogs to use this new dataset when they open
            self.aug_grid.parent_window = self
            print(f"🔄 AugmentationGrid paths refreshed with {len(image_files)} sandbox images.")
        except Exception as e:
            print(f"❌ Failed to refresh augmentation grid paths: {e}")

  