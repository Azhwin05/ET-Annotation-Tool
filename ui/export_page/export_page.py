from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QFrame, QFileDialog, QComboBox, QScrollArea, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import os, shutil, json
from ui.export_page.export_manager import create_export_version, load_versions
from ui.export_page.export_version_card import ExportVersionCard
from PyQt6.QtWidgets import QSizePolicy
from ui.export_page.export_manager import create_export_version, load_json_safe
from PyQt6.QtWidgets import QSizePolicy
class ExportPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.src_folder = None
        self.json_paths = {"annotation": None, "preprocess": None, "augment": None}
        self.annotation_data = {}
        self.custom_export_path = None  # ✅ Custom export path

        # === Global Dark Theme ===
        self.setStyleSheet("""
            QWidget {
                background-color: #1A1A24;
                color: white;
                font-family: 'Poppins';
            }
            QLabel {
                color: #E6E6F8;
                font-size: 13px;
            }
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                padding: 5px 10px;
                min-height: 28px;
                font-size: 12px;
                color: white;
            }
            QPushButton:hover { background-color: #3E3E5E; }
            QComboBox {
                background-color: #232334;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                padding: 4px;
                font-size: 13px;
                color: white;
            }
            QSlider::groove:horizontal {
                background-color: #2E2E3E;
                height: 6px;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background-color: #5A5AFF;
                width: 14px;
                border-radius: 7px;
                margin: -4px 0;
            }
        """)

        # === Main Layout ===
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(25, 15, 25, 15)
        main_layout.setSpacing(25)

        # === Left & Right Columns ===
        left_col = QVBoxLayout()
        right_col = QVBoxLayout()
        main_layout.addLayout(left_col, 3)
        main_layout.addLayout(right_col, 2)

        # === Title ===
        title = QLabel("Export Dataset")
        title.setFont(QFont("Poppins", 22, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_col.addWidget(title)
        left_col.setSpacing(14)

        # ----------------------------------------------------------------
        # 1️⃣ SOURCE IMAGES SECTION
        # ----------------------------------------------------------------
        src_frame = self.section_box("1️⃣ Source Images")
        sf = src_frame.layout()

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_select_folder = QPushButton("Select Image Folder")
        self.btn_select_folder.setFixedWidth(160)
        self.btn_select_folder.clicked.connect(self.select_folder)

        self.btn_add_images = QPushButton("Add Images")
        self.btn_add_images.setFixedWidth(140)
        self.btn_add_images.clicked.connect(self.add_images)

        self.btn_move_annot = QPushButton("➡ Move to Annotation Page")
        self.btn_move_annot.setFixedWidth(200)
        self.btn_move_annot.clicked.connect(self.move_to_annotation_page)

        btn_row.addWidget(self.btn_select_folder)
        btn_row.addWidget(self.btn_add_images)
        btn_row.addWidget(self.btn_move_annot)
        btn_row.addStretch()
        sf.addLayout(btn_row)

        self.src_label = QLabel("No folder selected")
        self.src_label.setWordWrap(True)
        self.src_label.setStyleSheet("font-size: 12px; color: #AAA;")

        self.dataset_info_label = QLabel("Images: 0 | Classes: 0 | Unlabelled: 0")
        self.dataset_info_label.setStyleSheet("color: #A0A0FF; font-size: 12px; margin-top: 4px;")

        sf.addWidget(self.src_label)
        sf.addWidget(self.dataset_info_label)
        sf.addStretch()
        left_col.addWidget(src_frame, 1)

        # ----------------------------------------------------------------
        # 2️⃣ TRAIN/VALID SPLIT
        # ----------------------------------------------------------------
        split_frame = self.section_box("2️⃣ Train / Validation Split")
        sl = split_frame.layout()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(50, 95)
        self.slider.setValue(80)
        self.slider.valueChanged.connect(self.update_split_label)
        self.split_label = QLabel("Training: 80% | Validation: 20%")
        self.split_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sl.addWidget(self.slider)
        sl.addWidget(self.split_label)
        left_col.addWidget(split_frame, 1)

        # ----------------------------------------------------------------
        # 3️⃣ IMPORT PIPELINES (JSONs)
        # ----------------------------------------------------------------
        pipeline_frame = self.section_box("3️⃣ Import Pipelines (Select JSONs)")
        pl = pipeline_frame.layout()
        pl.setContentsMargins(20, 10, 20, 10)
        pl.setSpacing(10)
        pipeline_frame.setMinimumHeight(260)
        pipeline_frame.setMaximumHeight(400)

        pl.setSpacing(6)

        def make_json_selector(label_text, key):
    # Outer frame box for each JSON selector
            outer_box = QFrame()
            outer_box.setStyleSheet("""
                QFrame {
                    background-color: #2A2A3A;
                    border: 1px solid #5A5AFF;
                    border-radius: 8px;
        }
    """)
            outer_layout = QVBoxLayout(outer_box)
            outer_layout.setContentsMargins(10, 6, 10, 6)
            outer_layout.setSpacing(4)

    # The actual button
            btn = QPushButton(label_text)
            btn.setFixedHeight(32)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda: self.select_json(key))
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #2E2E3E;
                    border: none;
                    border-radius: 6px;
                    font-size: 13px;
                    color: white;
                    padding: 6px;
        }
                QPushButton:hover { background-color: #3E3E5E; }
    """)

    # Info label below the button
            lbl = QLabel(f"No {key} file selected")
            lbl.setWordWrap(True)
            lbl.setStyleSheet("""
                font-size: 12px;
                color: #C0C0FF;
                margin-left: 4px;
                margin-bottom: 2px;
    """)

            outer_layout.addWidget(btn)
            outer_layout.addWidget(lbl)

            pl.addWidget(outer_box)
            return lbl



        self.ann_label = make_json_selector("Select Annotation JSON", "annotation")
        self.pre_label = make_json_selector("Select Preprocessing JSON", "preprocess")
        self.aug_label = make_json_selector("Select Augmentation JSON", "augment")
        left_col.addWidget(pipeline_frame, 2)
        left_col.addStretch()
        
        # ----------------------------------------------------------------
        # 4️⃣ EXPORT CONFIGURATION
        # ----------------------------------------------------------------
        export_frame = self.section_box("4️⃣ Export Configuration")
        ef = export_frame.layout()
        ef.setSpacing(8)
        ef.addWidget(QLabel("Select Export Format:"))
        self.format_dropdown = QComboBox()
        self.format_dropdown.addItems([
            "YOLOv8",
            "COCO JSON",
            "Pascal VOC",
            "TFRecord (TensorFlow)"
])

        ef.addWidget(self.format_dropdown)

        # ✅ Custom Location
        loc_layout = QHBoxLayout()
        self.btn_location = QPushButton("📂 Select Location")
        self.btn_location.setFixedWidth(120)
        self.btn_location.clicked.connect(self.select_export_location)
        self.lbl_location = QLabel("Default: /exports")
        self.lbl_location.setStyleSheet("color: #888; font-style: italic;")
        loc_layout.addWidget(self.btn_location)
        loc_layout.addWidget(self.lbl_location)
        ef.addLayout(loc_layout)

        self.btn_generate = QPushButton("Generate Export")
        self.btn_generate.setFixedHeight(30)
        self.btn_generate.clicked.connect(self.generate_export)
        ef.addWidget(self.btn_generate)
        right_col.addWidget(export_frame, 1)

        # ----------------------------------------------------------------
        # 5️⃣ VERSION MANAGEMENT
        # ----------------------------------------------------------------
        version_frame = self.section_box("5️⃣ Version Management")
        version_frame.layout().setSpacing(6)
        self.version_scroll = QScrollArea()
        self.version_scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        self.version_layout = QVBoxLayout(scroll_widget)
        self.version_layout.setContentsMargins(10, 10, 10, 10)
        self.version_layout.setSpacing(10)
        self.version_scroll.setWidget(scroll_widget)
        version_frame.layout().addWidget(self.version_scroll)
        right_col.addWidget(version_frame, 3)
        right_col.addStretch()

        for v in load_versions():
            self.add_version_card(v)
        # === Help Button (top-right corner) ===
        self.help_button = QPushButton("❓")
        self.help_button.setFixedSize(35, 35)
        self.help_button.setToolTip("Click for help about exporting datasets")

# 🔹 Position it absolutely (top-right corner)
        self.help_button.setStyleSheet("""
            QPushButton {
                background-color: #5A5AFF;
                color: white;
                border-radius: 8px;
                font-weight: bold;
                font-size: 16px;
    }
            QPushButton:hover { background-color: #7A7AFF; }
""")
        self.help_button.setParent(self)
        self.help_button.move(self.width() - 60, 20)  # adjust position
        self.help_button.clicked.connect(self.show_help_popup)
        self.resizeEvent = self._on_resize  # so it stays pinned on resize
        
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(720)

    # --------------------------------------------------------
    # Helper Functions
    # --------------------------------------------------------
    def section_box(self, title):
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #232334;
                border-radius: 10px;
                padding: 8px 12px;
            }
        """)
        vbox = QVBoxLayout(frame)
        label = QLabel(title)
        label.setStyleSheet("font-weight: bold; color: #B0B0FF; font-size: 15px;")
        vbox.addWidget(label)
        return frame

    def select_folder(self):
     """Select base dataset folder, reset previous info, and optionally attach JSON."""
     folder = QFileDialog.getExistingDirectory(self, "Select Image Folder")
     if not folder:
        return

    # 🧹 Reset all prior info (roboflow-style)
     self.src_folder = folder
     self.annotation_data = {}
     self.json_paths["annotation"] = None
     self.src_label.setText(f"📁 {os.path.basename(folder)} (…)")
     self.src_label.setToolTip(folder)

     self.dataset_info_label.setText("Images: 0 | Classes: 0 | Unlabelled: 0")

    # 🧮 Count all images in the selected folder
     # 🧮 Count all images in the selected folder (including subfolders)
     image_files = []
     for root, _, files in os.walk(folder):
        for f in files:
            if f.lower().endswith(('.jpg', '.jpeg', '.png')):
                image_files.append(os.path.join(root, f))
     total_images = len(image_files)


    # 🧩 Ask to attach annotation JSON manually
     reply = QMessageBox.question(
        self,
        "Attach Annotation JSON",
        "Would you like to attach an annotation JSON for this dataset?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    )
     class_count = 0
     unlabelled = total_images
     annotated_images = 0

     if reply == QMessageBox.StandardButton.Yes:
        json_path, _ = QFileDialog.getOpenFileName(self, "Select Annotation JSON", "", "JSON Files (*.json)")
        if json_path:
            self.json_paths["annotation"] = json_path
            self.ann_label.setText(f"📄 {os.path.basename(json_path)}")

            try:
                with open(json_path, "r") as f:
                    data = json.load(f)
                anns = data.get("annotations", {})
                classes = set()

                for img, objs in anns.items():
                    if objs:
                        annotated_images += 1
                        for obj in objs:
                            classes.add(obj.get("label"))

                class_count = len(classes)
                unlabelled = max(total_images - annotated_images, 0)
            except Exception as e:
                print("⚠️ JSON parse error:", e)

    # 🧠 Update display with fresh stats
     self.dataset_info_label.setText(
        f"Images: {total_images} | Classes: {class_count} | Unlabelled: {unlabelled}"
    )
     self.update_split_label()



    def add_images(self):
     """Add new individual images (replace previous add batch) and refresh annotation."""
     files, _ = QFileDialog.getOpenFileNames(
        self, "Select Images to Add", "", "Images (*.png *.jpg *.jpeg *.bmp *.tiff)"
    )
     if not files:
        return

     if not self.src_folder:
        QMessageBox.warning(self, "No Folder", "Please select a source image folder first.")
        return

    # 🧹 Create or reset 'added_images' workspace
     workspace_dir = os.path.join(self.src_folder, "added_images")
     if not os.path.exists(workspace_dir):
        os.makedirs(workspace_dir)

     os.makedirs(workspace_dir, exist_ok=True)

     added = 0
     for f in files:
        dst = os.path.join(workspace_dir, os.path.basename(f))
        shutil.copy2(f, dst)
        added += 1

    # 🧠 Update dataset stats
     text = self.dataset_info_label.text()
     try:
        total = len(os.listdir(self.src_folder)) + added

        class_part = text.split("|")[1].strip()
        unl_part = int(text.split("|")[2].split(":")[1].strip()) + added
        self.dataset_info_label.setText(
            f"Images: {total} | {class_part} | Unlabelled: {unl_part}"
        )
     except:
        self.dataset_info_label.setText(f"Images: {added} | Classes: 0 | Unlabelled: {added}")
 
     QMessageBox.information(self, "Images Added", f"✅ {added} new image(s) added!")

    # 🔁 Refresh annotation page immediately
     try:
        if self.parent_window and hasattr(self.parent_window, "annotation_page"):
            imgs = []
            # Include main folder + added_images
            for sub in [self.src_folder, workspace_dir]:
                for f in os.listdir(sub):
                    if f.lower().endswith(('.jpg', '.jpeg', '.png')):
                        imgs.append(os.path.join(sub, f))
            if hasattr(self.parent_window, "dataset"):
                self.parent_window.dataset.add_images(imgs)

            self.parent_window.annotation_page.load_images_from_dataset(imgs)
            QMessageBox.information(self, "Annotation Synced", "🖼️ New images are now visible in Annotation Tab.")
     except Exception as e:
        print("⚠️ Could not refresh annotation tab:", e)


      


    def move_to_annotation_page(self):
     """Switch to Annotation Page (MainWindow → Annotate)."""
     try:
        if self.parent_window:
            # ✅ Directly tell MainWindow to open annotation tab
            self.parent_window.page_layout.setCurrentIndex(2)
            self.parent_window.toolbar.setVisible(True)

            # Optionally load dataset images
            if hasattr(self.parent_window, "dataset") and self.parent_window.dataset.get_all_images():
                imgs = self.parent_window.dataset.get_all_images()
                self.parent_window.annotation_page.load_images_from_dataset(imgs)

            # ✅ Feedback popup
            QMessageBox.information(
                self,
                "Switched!",
                "🔁 Opened Annotation Page.\nYou can start annotating your unlabelled images!"
            )
        else:
            QMessageBox.warning(self, "Error", "Parent window not found.")
     except Exception as e:
        QMessageBox.critical(self, "Navigation Error", f"Failed to move: {e}")




    def update_split_label(self):
        train = self.slider.value()
        val = 100 - train
        text = self.dataset_info_label.text()
        total = 0
        if "Images:" in text:
            try:
                total = int(text.split("|")[0].split(":")[1].strip())
            except:
                pass
        train_count = int(total * train / 100)
        val_count = total - train_count
        self.split_label.setText(f"Training: {train}% ({train_count}) | Validation: {val}% ({val_count})")

    def add_version_card(self, info):
        card = ExportVersionCard(info)
        self.version_layout.addWidget(card)

   

    def generate_export(self):
     """Generate final dataset export using selected pipelines."""
     try:
        export_format = self.format_dropdown.currentText()
        train_ratio = self.slider.value() / 100.0
        val_ratio = 1.0 - train_ratio

        # --- Validate JSON selections ---
        missing = [k for k, v in self.json_paths.items() if not v]
        if "annotation" in missing:
            QMessageBox.warning(self, "Missing Annotation JSON", "Please select an annotation JSON before exporting.")
            return

        # --- Prepare and load pipeline configs ---
        pipelines = self.json_paths.copy()
        annotation_cfg = load_json_safe(pipelines.get("annotation"))
        preprocess_cfg = load_json_safe(pipelines.get("preprocess"))
        augment_cfg = load_json_safe(pipelines.get("augment"))

        # --- Run export ---
        export_root = create_export_version(
            annotation_cfg,
            preprocess_cfg,
            augment_cfg,
            export_format,
            pipelines,
            custom_path=self.custom_export_path  # ✅ Pass custom path
        )

        # --- Success popup ---
        QMessageBox.information(
            self,
            "✅ Export Complete",
            f"Dataset exported successfully!\n\n"
            f"📁 Location: {export_root}\n"
            f"🔹 Annotation: {os.path.basename(pipelines.get('annotation', '-'))}\n"
            f"🔹 Preprocess: {os.path.basename(pipelines.get('preprocess', '-'))}\n"
            f"🔹 Augment: {os.path.basename(pipelines.get('augment', '-'))}"
        )

        # --- Add to Version Cards ---
        info = {
            "path": export_root,
            "format": export_format,
            "pipelines": {
                "annotation": os.path.basename(pipelines.get("annotation", "-")),
                "preprocess": os.path.basename(pipelines.get("preprocess", "-")),
                "augment": os.path.basename(pipelines.get("augment", "-")),
            },
        }
        self.add_version_card(info)

     except Exception as e:
        QMessageBox.critical(self, "Export Error", f"❌ Export failed:\n{str(e)}")

           
        # --------------------------------------------------------
    # JSON SELECTOR
    # --------------------------------------------------------
    def select_json(self, key):
        """Allow manual JSON selection for annotation/preprocess/augment."""
        path, _ = QFileDialog.getOpenFileName(
            self, f"Select {key.title()} JSON", "", "JSON Files (*.json)"
        )
        if not path:
            return

        # 🆕 Always replace latest file
        self.json_paths[key] = path
        name = os.path.basename(path)

        if key == "annotation":
            self.ann_label.setText(f"📄 {name}")
        elif key == "preprocess":
            self.pre_label.setText(f"📄 {name}")
        elif key == "augment":
            self.aug_label.setText(f"📄 {name}")

        QMessageBox.information(
            self,
            "JSON Loaded",
            f"✅ {key.title()} JSON loaded successfully!"
        )

    def select_export_location(self):
        """Select a custom directory for exporting the dataset."""
        folder = QFileDialog.getExistingDirectory(self, "Select Export Directory")
        if folder:
            self.custom_export_path = folder
            self.lbl_location.setText(f"📂 {os.path.basename(folder)}")
            self.lbl_location.setToolTip(folder)
            self.lbl_location.setStyleSheet("color: #A0A0FF; font-weight: bold;")
        else:
            self.custom_export_path = None
            self.lbl_location.setText("Default: /exports")
            self.lbl_location.setStyleSheet("color: #888; font-style: italic;")

    # --------------------------------------------------------
    # 🆘 HELP BUTTON + POPUP
    # --------------------------------------------------------
    def _on_resize(self, event):
        """Keep help button pinned to top-right even when resized."""
        if hasattr(self, "help_button"):
            self.help_button.move(self.width() - 60, 20)
        return super().resizeEvent(event)

    def show_help_popup(self):
        """Display Export Page help info."""
        msg = QMessageBox(self)
        msg.setWindowTitle("📦 Export Page Help")
        msg.setText(
           "Export Page Help",
            "💡 **How to Use the Export Page:**\n\n"
            "1️⃣ **Select Your Image Folder**  \n"
            "   → Choose the folder that contains your finalized (augmented or annotated) images.\n\n"
            "2️⃣ **(Optional) Attach Annotation JSON**  \n"
            "   → Load your bounding box annotation file (e.g., *et.annotation.json* or *autosave_annotations.json*).\n\n"
            "3️⃣ **Adjust Train / Validation Split**  \n"
            "   → Use the slider to control how your dataset is divided for training and validation.\n\n"
            "4️⃣ **Choose Export Format**  \n"
            "   → Supported formats include **YOLOv8**, **COCO**, **Pascal VOC**, and **TFRecord**.\n\n"
            "5️⃣ **Generate the Export Dataset**  \n"
            "   → Click **'Generate Export'** to automatically create a structured, ready-to-train dataset.\n\n"
            "6️⃣ **Attach the Correct JSON from the Pipeline Folder**  \n"
            "   → Always select the annotation JSON corresponding to your last saved pipeline, found under:\n"
            "     • *pipelines/annotation/ann_vX.json* (for annotations)\n"
            "     • *pipelines/augmentation/aug_vX.json* (for augmentations)\n"
            "   → This ensures your exported dataset is linked with the correct version metadata.\n\n"
            "✨ **Tip:** All generated export versions appear on the right under *Version Management* for quick access."
        )
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setStyleSheet("""
            QMessageBox {
                background-color: #1E1E2E;
                color: white;
                font-family: 'Poppins';
                font-size: 13px;
            }
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                color: white;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #3E3E5E;
            }
        """)
        msg.exec()
