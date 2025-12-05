from PyQt6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QPushButton,
    QScrollArea,
    QMessageBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
import cv2, os
from utils.undo_helpers import push_state_change
from .collapsible_section import CollapsibleSection
from .dataset_loader_panel import DatasetLoaderPanel
from .orientation_panel import OrientationPanel
from .resize_crop_panel import ResizeCropPanel
from .color_adjust_panel import ColorAdjustPanel
from .quality_panel import QualityPanel
from .organization_panel import OrganizationPanel
from .preview_export_panel import PreviewExportPanel
import os, json
import shutil
from utils.undo_helpers import push_state_change

# import preprocessing functions
from utils import preprocessing
from PyQt6.QtWidgets import QSizePolicy

class PreprocessingPage(QWidget):
    def __init__(self, parent_window=None):
        super().__init__()

        self.main_window = parent_window
        # keep reference for dataset access
        os.makedirs("datasets/previews", exist_ok=True)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background-color: #1a1a24; border: none;")

        container = QWidget()
        self.container_layout = QVBoxLayout(container)

        # Header
        # Header row with Help button
        # Header row with title + help button
        header_layout = QHBoxLayout()

        # Title
        title = QLabel("⚙️ Preprocessing Workflow")
        title.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft)
        header_layout.addWidget(title)
        header_layout.addStretch()

        # Help button (purple + ?)
        btn_help = QPushButton("?")
        btn_help.setFixedSize(40, 40)
        btn_help.setToolTip("Help: Preprocessing Workflow Guide")
        btn_help.setStyleSheet(
            """
    QPushButton {
        background-color: #5A5AFF;
        color: white;
        font-size: 20px;
        font-weight: bold;
        border-radius: 6px;
    }
    QPushButton:hover { background-color: #3E3E5E; }
        """
        )
        btn_help.clicked.connect(self.show_help_preprocessing)

        header_layout.addWidget(btn_help)

        # Add header row to main container
        self.container_layout.addLayout(header_layout)

        # Add collapsible sections
        self.dataset_loader_panel = DatasetLoaderPanel()
        self.orientation_panel = OrientationPanel()
        self.resize_crop_panel = ResizeCropPanel()
        self.color_adjust_panel = ColorAdjustPanel()
        self.quality_panel = QualityPanel()
        self.organization_panel = OrganizationPanel()
        self.preview_export_panel = PreviewExportPanel(self)

        self.config = {
            "auto_orient": False,
            "format": "JPG",
            "color_mode": "RGB",
            "resize": "416x416",
            "custom_width": 416,
            "custom_height": 416,
            "crop_black": False,
            "grayscale": False,
            "equalize": False,
            "brightness": 0,
            "contrast": 0,
            "saturation": 0,
            "hue": 0,
            "normalize": False,
            "denoise": False,
            "sharpen": False,
        }

        # Wire UI -> undoable state changes, then paint UI from state
        self._connect_option_signals()
        self.refresh_ui()

        # ---- Collapsible sections ----
        self.container_layout.addWidget(
            CollapsibleSection("Step 1. Load Dataset", self.dataset_loader_panel, "📂")
        )
        self.container_layout.addWidget(
            CollapsibleSection(
                "Step 2. Orientation & Format Fix", self.orientation_panel, "🖼"
            )
        )
        self.container_layout.addWidget(
            CollapsibleSection(
                "Step 3. Image Resizing & Cropping", self.resize_crop_panel, "📏"
            )
        )
        self.container_layout.addWidget(
            CollapsibleSection(
                "Step 4. Color & Intensity Adjustments", self.color_adjust_panel, "🎨"
            )
        )
        self.container_layout.addWidget(
            CollapsibleSection(
                "Step 5. Image Quality Cleanup", self.quality_panel, "✨"
            )
        )
        self.container_layout.addWidget(
            CollapsibleSection(
                "Step 6. Dataset Organization", self.organization_panel, "📑"
            )
        )
        self.container_layout.addWidget(
            CollapsibleSection(
                "Step 7. Preview & Export", self.preview_export_panel, "📦"
            )
        )

        # ---- Run button ----
        run_button = QPushButton("▶ Run Preprocessing")
        run_button.setStyleSheet(
            """
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 12px;
                font-size: 16px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #45a049; }
        """
        )
        run_button.clicked.connect(self.run_preprocessing)
        self.container_layout.addWidget(
            run_button, alignment=Qt.AlignmentFlag.AlignCenter
        )

        self.container_layout.addStretch()
        
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(720)

        # ---- Scroll + outer layout ----
        scroll.setWidget(container)
        layout = QVBoxLayout(self)
        layout.addWidget(scroll)

        # ---- Save Pipeline button ----
        self.save_pipeline_btn = QPushButton("💾 Save Pipeline")
        self.save_pipeline_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #1E90FF;
                color: white;
                padding: 12px;
                font-size: 16px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #1C86EE; }
        """
        )
        self.save_pipeline_btn.clicked.connect(self.save_pipeline)
        self.container_layout.addWidget(
            self.save_pipeline_btn, alignment=Qt.AlignmentFlag.AlignCenter
        )

    def _setCombo(self, combo, text):
        idx = combo.findText(text)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def refresh_ui(self):
        c = self.config
        # Orientation/format
        self.orientation_panel.auto_orient.setChecked(c["auto_orient"])
        self._setCombo(self.orientation_panel.format_combo, c["format"])
        self._setCombo(self.orientation_panel.color_combo, c["color_mode"])

        # Resize/crop
        self._setCombo(self.resize_crop_panel.resize_combo, c["resize"])
        self.resize_crop_panel.width_spin.setValue(c["custom_width"])
        self.resize_crop_panel.height_spin.setValue(c["custom_height"])
        self.resize_crop_panel.crop_black.setChecked(c["crop_black"])

        # Color/intensity
        self.color_adjust_panel.grayscale.setChecked(c["grayscale"])
        self.color_adjust_panel.equalize.setChecked(c["equalize"])
        if hasattr(self.color_adjust_panel, "brightness_slider"):
            self.color_adjust_panel.brightness_slider.setValue(c["brightness"])
        if hasattr(self.color_adjust_panel, "contrast_slider"):
            self.color_adjust_panel.contrast_slider.setValue(c["contrast"])
        if hasattr(self.color_adjust_panel, "saturation_slider"):
            self.color_adjust_panel.saturation_slider.setValue(c["saturation"])
        if hasattr(self.color_adjust_panel, "hue_slider"):
            self.color_adjust_panel.hue_slider.setValue(c["hue"])
        self.color_adjust_panel.normalize.setChecked(c["normalize"])

        # Quality
        self.quality_panel.denoise.setChecked(c["denoise"])
        self.quality_panel.sharpen.setChecked(c["sharpen"])

    def show_help_preprocessing(self):
        """Show instructions for how to use the Preprocessing Page."""
        help_text = (
            "🛠 Preprocessing Workflow Instructions:\n\n"
            "1. Step 1 – Load Dataset:\n"
            "   • Import your dataset of images for processing.\n\n"
            "2. Step 2 – Orientation & Format Fix:\n"
            "   • Auto-correct rotated images.\n"
            "   • Convert to desired format (JPEG, PNG, etc).\n\n"
            "3. Step 3 – Image Resizing & Cropping:\n"
            "   • Resize to common sizes (416x416, 640x640, or custom).\n"
            "   • Optionally crop black borders.\n\n"
            "4. Step 4 – Color & Intensity Adjustments:\n"
            "   • Convert to grayscale, normalize values.\n"
            "   • Adjust brightness, contrast, saturation, or hue.\n\n"
            "5. Step 5 – Image Quality Cleanup:\n"
            "   • Denoise, sharpen images.\n"
            "   • Detect/remove blurred or duplicate images.\n\n"
            "6. Step 6 – Dataset Organization:\n"
            "   • Reorganize dataset into proper folders/classes.\n\n"
            "7. Step 7 – Preview & Export:\n"
            "   • Compare before/after results.\n"
            "   • Save/export the preprocessed dataset.\n\n"
            "⚡ Finally, click 'Run Preprocessing' to apply all selected steps."
        )
        QMessageBox.information(self, "Help - Preprocessing Workflow", help_text)

    def _connect_option_signals(self):
        # Orientation & format
        self.orientation_panel.auto_orient.toggled.connect(
            lambda v: self.set_preprocess_option("auto_orient", bool(v))
        )
        self.orientation_panel.format_combo.currentTextChanged.connect(
            lambda t: self.set_preprocess_option("format", t)
        )
        self.orientation_panel.color_combo.currentTextChanged.connect(
            lambda t: self.set_preprocess_option("color_mode", t)
        )

        # Resize/crop
        self.resize_crop_panel.resize_combo.currentTextChanged.connect(
            lambda t: self.set_preprocess_option("resize", t)
        )
        self.resize_crop_panel.width_spin.valueChanged.connect(
            lambda v: self.set_preprocess_option("custom_width", int(v))
        )
        self.resize_crop_panel.height_spin.valueChanged.connect(
            lambda v: self.set_preprocess_option("custom_height", int(v))
        )
        self.resize_crop_panel.crop_black.toggled.connect(
            lambda v: self.set_preprocess_option("crop_black", bool(v))
        )

        # Color/intensity
        self.color_adjust_panel.grayscale.toggled.connect(
            lambda v: self.set_preprocess_option("grayscale", bool(v))
        )
        self.color_adjust_panel.equalize.toggled.connect(
            lambda v: self.set_preprocess_option("equalize", bool(v))
        )
        if hasattr(self.color_adjust_panel, "brightness_slider"):
            self.color_adjust_panel.brightness_slider.valueChanged.connect(
                lambda v: self.set_preprocess_option("brightness", int(v))
            )
        if hasattr(self.color_adjust_panel, "contrast_slider"):
            self.color_adjust_panel.contrast_slider.valueChanged.connect(
                lambda v: self.set_preprocess_option("contrast", int(v))
            )
        if hasattr(self.color_adjust_panel, "saturation_slider"):
            self.color_adjust_panel.saturation_slider.valueChanged.connect(
                lambda v: self.set_preprocess_option("saturation", int(v))
            )
        if hasattr(self.color_adjust_panel, "hue_slider"):
            self.color_adjust_panel.hue_slider.valueChanged.connect(
                lambda v: self.set_preprocess_option("hue", int(v))
            )
        self.color_adjust_panel.normalize.toggled.connect(
            lambda v: self.set_preprocess_option("normalize", bool(v))
        )

        # Quality
        self.quality_panel.denoise.toggled.connect(
            lambda v: self.set_preprocess_option("denoise", bool(v))
        )
        self.quality_panel.sharpen.toggled.connect(
            lambda v: self.set_preprocess_option("sharpen", bool(v))
        )

    # ------------------------------------------------------------------
    # Run Preprocessing
    # ------------------------------------------------------------------
    def run_preprocessing(self):
     """
      Instead of saving modified images, record preprocessing configuration
     and generate only a preview pair for visual check.
     """
     try:
        file_paths = [
            self.dataset_loader_panel.list_widget.item(i).text()
            for i in range(self.dataset_loader_panel.list_widget.count())
        ]

        if not file_paths:
            QMessageBox.warning(self, "No Dataset", "Please upload or select a dataset first!")
            return

        options = self.config.copy()
        # --- Save only metadata ---
        os.makedirs("pipelines/preprocessing", exist_ok=True)
        version_number = (
            len([f for f in os.listdir("pipelines/preprocessing") if f.endswith(".json")]) + 1
        )

        pipeline_json = {
            "version": f"pre_v{version_number}",
            "base_version": "Annotated Dataset",
            "preprocessing": options,
            "applied_on": len(file_paths),
            "preview_images": []
        }

        # --- Create lightweight before/after preview for UI ---
        sample_path = file_paths[0]
        img = cv2.imread(sample_path)
        if img is None:
            QMessageBox.warning(self, "Preprocessing", "Could not load preview image.")
            return

        img_preview = preprocessing.force_color_mode(img, options["color_mode"])
        if options["resize"] == "416x416":
            img_preview = preprocessing.resize_image(img_preview, (416, 416))
        elif options["resize"] == "640x640":
            img_preview = preprocessing.resize_image(img_preview, (640, 640))
        elif options["resize"] == "Custom":
            img_preview = preprocessing.resize_image(
                img_preview, (options["custom_width"], options["custom_height"])
            )
        if options["crop_black"]:
            img_preview = preprocessing.crop_black_borders(img_preview)

        os.makedirs("datasets/previews", exist_ok=True)
        before_path = os.path.join("datasets/previews", "pre_before.jpg")
        after_path = os.path.join("datasets/previews", "pre_after.jpg")
        cv2.imwrite(before_path, cv2.imread(sample_path))
        cv2.imwrite(after_path, img_preview)
        pipeline_json["preview_images"] = [before_path, after_path]

        save_path = os.path.join("pipelines/preprocessing", f"{pipeline_json['version']}.json")
        with open(save_path, "w") as f:
            json.dump(pipeline_json, f, indent=2)

        self.preview_export_panel.update_preview(before_path, after_path, {sample_path: img_preview})
        QMessageBox.information(
            self,
            "Preprocessing Recorded",
            f"✅ Preprocessing pipeline saved as metadata only!\nFile: {save_path}\n\n"
            f"No dataset images modified. Total dataset size: {len(file_paths)}",
        )

     except Exception as e:
        QMessageBox.critical(self, "Preprocessing Error", f"❌ {e}")



    def save_pipeline(self):
     """Save preprocessing configuration as JSON pipeline (for Export Tab)."""
     os.makedirs("pipelines/preprocessing", exist_ok=True)

    # ✅ Count existing files safely
     version_number = (
        len(
            [
                f
                for f in os.listdir("pipelines/preprocessing")
                if f.endswith(".json")
            ]
        )
        + 1
    )

    # --- Collect current preprocessing options ---
     options = {
        "auto_orient": self.orientation_panel.auto_orient.isChecked(),
        "format": self.orientation_panel.format_combo.currentText(),
        "color_mode": self.orientation_panel.color_combo.currentText(),
        "resize": self.resize_crop_panel.resize_combo.currentText(),
        "custom_width": self.resize_crop_panel.width_spin.value(),
        "custom_height": self.resize_crop_panel.height_spin.value(),
        "crop_black": self.resize_crop_panel.crop_black.isChecked(),
        "grayscale": self.color_adjust_panel.grayscale.isChecked(),
        "equalize": self.color_adjust_panel.equalize.isChecked(),
        "brightness": self.color_adjust_panel.brightness_slider.value(),
        "contrast": self.color_adjust_panel.contrast_slider.value(),
        "saturation": self.color_adjust_panel.saturation_slider.value(),
        "hue": self.color_adjust_panel.hue_slider.value(),
        "normalize": self.color_adjust_panel.normalize.isChecked(),
        "denoise": self.quality_panel.denoise.isChecked(),
        "sharpen": self.quality_panel.sharpen.isChecked(),
    }

     # --- Save everything in JSON ---
     pipeline_json = {
        "version": f"pre_v{version_number}",
        "base_version": "Annotated Dataset",
        "preprocessing": options
    }

     save_path = os.path.join(
        "pipelines/preprocessing", f"{pipeline_json['version']}.json"
    )
     with open(save_path, "w") as f:
        json.dump(pipeline_json, f, indent=2)

     QMessageBox.information(
        self,
        "Pipeline Saved",
        f"✅ Preprocessing pipeline saved as {save_path}\n"
        f"No new dataset images were created — metadata only.",
    )

    def set_preprocess_option(self, key, value):
        """
        Push a small, undoable change to preprocessing config.
        Coalesced under 'pre-cfg' to avoid spamming history if user slides quickly.
        """

        def get_state():
            return self.config.copy()

        def set_state(st):
            self.config = st
            self.refresh_ui()

        def apply_change(st):
            st[key] = value
            return st

        push_state_change(
            history=self.main_window.history,
            description=f"Change preprocess {key}",
            get_state=get_state,
            set_state=set_state,
            apply_change=apply_change,
            coalesce_key="pre-cfg",
            cost=1,
        )
