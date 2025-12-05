from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QStackedLayout,
    QPushButton,
    QFileDialog,
    QSlider,
    QComboBox,
    QMessageBox,
    QMenu,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeyEvent
from ui.preprocessing_page.preprocessing_page import PreprocessingPage
import os
import json

# Utils
from utils.config import APP_NAME, WINDOW_SIZE
from utils.history_manager import HistoryManager
from utils.class_manager import ClassManager
from PyQt6.QtGui import QKeyEvent, QIcon
from utils.annotation_store import AnnotationStore
from ui.export_page.export_page import ExportPage


# Data
from data.dataset_manager import DatasetManager

# UI components
from ui.toolbar import ToolBar
from ui.import_panel import ImportPanel
from ui.image_preview_panel import ImagePreviewPanel
from ui.annotate_page.annotate_page import AnnotatePage
from ui.conveyor_page import ConveyorPage
from data.conveyor_dataset_manager import ConveyorDatasetManager
from ui.project_dashboard import ProjectDashboard  # ✅ NEW


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        from PyQt6.QtWidgets import QSizePolicy

        # ✅ Global window expansion policy
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(720)
        self.setMinimumWidth(1280)

        self.setWindowTitle(APP_NAME)
        self.resize(*WINDOW_SIZE)
        self.annotation_store = None

        # === Managers ===
        self.dataset = DatasetManager()
        self.conveyor_dataset = (
            ConveyorDatasetManager()
        )  # ✅ Separate dataset for conveyor images
        self.history = HistoryManager(max_cost=200)
        self.class_manager = ClassManager()
        self.current_image_index = 0

        # === Central Widget ===
        central_widget = QWidget()
        self.main_layout = QHBoxLayout(central_widget)

        # === Toolbar (Initially Hidden) ===
        self.toolbar = ToolBar()
        self.toolbar.setVisible(False)
        self.main_layout.addWidget(self.toolbar)
        from PyQt6.QtCore import Qt, QSize  # <-- QSize comes from QtCore
        from PyQt6.QtGui import QIcon

        # ✅ Add Global Help Button to Toolbar
        self.btn_global_help = QPushButton()
        self.btn_global_help.setIcon(QIcon("ui/icons/help.png"))
        self.btn_global_help.setIconSize(QSize(24, 24))
        # <-- use your question mark icon
        self.btn_global_help.setFixedSize(40, 40)
        self.btn_global_help.setToolTip("General Help - How to use Annotation Tool")
        self.btn_global_help.setStyleSheet(
            """
    QPushButton {
        background-color: transparent;
        border: none;
    }
    QPushButton:hover {
        background-color: #3E3E5E;
        border-radius: 6px;
    }
    QPushButton:pressed {
        background-color: #5A5AFF;
        border-radius: 6px;
    }
"""
        )
        self.btn_global_help.clicked.connect(self.show_global_help)
        self.toolbar.layout().addWidget(
            self.btn_global_help
        )  # attach to existing toolbar layout

        # === Page Container ===
        self.page_container = QWidget()
        self.page_layout = QStackedLayout()
        self.page_container.setLayout(self.page_layout)

        # === Project Dashboard (Page 0) ===
        self.project_dashboard = ProjectDashboard(self)
        self.project_dashboard.project_opened.connect(self.open_project_workspace)
        self.page_layout.addWidget(self.project_dashboard)

        # === Import Panel (Page 1) ===
        self.import_panel = ImportPanel()
        self.import_panel.imagesImported.connect(self.handle_imported_images)
        self.page_layout.addWidget(self.import_panel)

        # === Preview Panel (Page 1) ===
        self.preview_panel = ImagePreviewPanel(self.dataset, self.show_image)
        self.page_layout.addWidget(self.preview_panel)

        # === Annotation Page (Page 2) ===
        self.annotation_page = AnnotatePage(
            self.dataset,
            self.history,
            self.class_manager,
            self.prev_image,
            self.next_image,
        )
        self.page_layout.addWidget(self.annotation_page)
        # === File Button at Top of Sidebar ===
        self.btn_file = QPushButton("File")
        self.btn_file.setFixedHeight(40)
        self.btn_file.setStyleSheet(
            """
            QPushButton {
                background-color: #3A3A5C;
                border: 1px solid #5A5AFF;
                border-radius: 5px;
                font-size: 12px;
                color: white;
    }
            QPushButton:hover { background-color: #3E3E5E; }
            QPushButton:pressed { background-color: #5A5AFF; }
"""
        )

        # Dropdown menu
        file_menu = QMenu(self)
        file_menu.addAction("Save", self.annotation_page.save_project)
        file_menu.addAction("Save As", self.annotation_page.save_project_as)
        file_menu.addAction("Open Project", self.annotation_page.open_project)

        themes_menu = file_menu.addMenu("Themes")
        themes_menu.addAction(
            "Switch to Light Theme", self.annotation_page.set_light_theme
        )
        themes_menu.addAction(
            "Switch to Dark Theme", self.annotation_page.set_dark_theme
        )

        self.btn_file.setMenu(file_menu)

        # Add File button to sidebar at the top
        self.toolbar.layout().insertWidget(0, self.btn_file)

        # === Augmentation Page (Page 3) ===
        # === Augmentation Page (Page 3) ===
        from ui.augmentation_page.augmentation_page import AugmentationPage

        self.augmentation_page = AugmentationPage(self)

        # ✅ Pass the same annotation_store and class_manager used in Annotation Tab
        self.augmentation_page.annotation_store = self.annotation_store
        self.augmentation_page.class_manager = self.class_manager

        self.page_layout.addWidget(self.augmentation_page)

        # === Preprocessing Page (Page 4) ===
        # === Preprocessing Page (Page 4) ===
        # === Preprocessing Page (Page 4) ===
        self.preprocessing_page = PreprocessingPage(self)  # pass self here!
        # double ensure
        self.page_layout.addWidget(self.preprocessing_page)

        # === Conveyor Page (Page 5) === ✅ NEW
        self.conveyor_page = ConveyorPage(self.conveyor_dataset)
        self.page_layout.addWidget(self.conveyor_page)
        # === Export Page (Page 6) === ✅ NEW
        self.export_page = ExportPage(self)
        self.page_layout.addWidget(self.export_page)

        self.main_layout.addWidget(self.page_container)
        self.setCentralWidget(central_widget)
        from ui.widgets.toast import ToastManager

        self.toasts = ToastManager(self)
        # === History signals → toolbar + toasts ===

        def _on_hist_changed(can_undo, can_redo, undo_label, redo_label):
            self.toolbar.btn_undo.setEnabled(can_undo)
            self.toolbar.btn_redo.setEnabled(can_redo)
            self.toolbar.btn_undo.setToolTip(
                f"Undo: {undo_label}" if undo_label else "Undo"
            )
            self.toolbar.btn_redo.setToolTip(
                f"Redo: {redo_label}" if redo_label else "Redo"
            )

        def _on_hist_performed(kind: str, label: str):
            if not label:
                return
            if kind == "push":
                self.toasts.show(f"✅ Done: {label}")
            elif kind == "undo":
                self.toasts.show(f"↩️ Undid: {label}")
            elif kind == "redo":
                self.toasts.show(f"↪️ Redid: {label}")

        self.history.changed.connect(_on_hist_changed)
        self.history.performed.connect(_on_hist_performed)
        _on_hist_changed(False, False, "", "")

        self.setStyleSheet("background-color: #12121C; color: white;")

        # === Toolbar Button Connections ===
        self.connect_toolbar_buttons()
        self.toolbar.btn_help_general.clicked.connect(self.show_global_help)

    def show_global_help(self):
        help_text = (
            "📘 General Help - Annotation Tool\n\n"
            "1. Import Images → Use the Import button on the left.\n"
            "2. Annotate Page → Draw or auto-detect boxes.\n"
            "3. Review Tab → Manage unlabelled and labelled annotations.\n"
            "4. Preprocessing Page → Resize, normalize, enhance datasets.\n"
            "5. Conveyor Page → Preview and verify empty conveyor images.\n"
            "6. Export → Save annotations in YOLO, VOC, COCO, TFRecord formats.\n\n"
            "💡 Tips:\n"
            " • Use the Undo/Redo buttons for mistakes.\n"
            " • Hover over any icon to see what it does.\n"
            " • Help (H) buttons in each page give page-specific instructions."
        )
        from PyQt6.QtWidgets import QMessageBox

        QMessageBox.information(self, "General Help", help_text)

    # ------------------------------------------------------------------
    # Toolbar Connections
    # ------------------------------------------------------------------
    def connect_toolbar_buttons(self):
        self.toolbar.btn_annotate.clicked.connect(self.switch_to_annotate)
        self.toolbar.btn_augment.clicked.connect(self.switch_to_augment)
        self.toolbar.btn_preprocess.clicked.connect(self.switch_to_preprocess)
        self.toolbar.btn_conveyor.clicked.connect(self.switch_to_conveyor)
        self.toolbar.btn_export.clicked.connect(self.switch_to_export)
        self.toolbar.btn_add_images.clicked.connect(self.import_more_images)  # ✅ NEW
        self.toolbar.btn_undo.clicked.connect(self.undo_action)
        self.toolbar.btn_redo.clicked.connect(self.redo_action)
        """self.toolbar.btn_delete.clicked.connect(self.delete_selected_images)"""

    def switch_to_annotation(self):
        """Allow Export Page to open the Annotation Page."""
        try:
            self.page_layout.setCurrentIndex(3)  # 3 = Annotate Page index
            self.toolbar.setVisible(True)
            QMessageBox.information(
                self,
                "Moving to Annotation Page",
                "➡ Opening Annotation Page...\nYou can now label unlabelled images.",
            )
            print("✅ Switched to Annotation Page from Export Page.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to switch: {str(e)}")

    def go_to_augmentation_from_preprocess(self):
        """Allow Preprocessing panel to jump to Augmentation page"""
        self.page_layout.setCurrentIndex(4)  # 4 = Augmentation Page

    # ------------------------------------------------------------------
    # Augmentation / Preprocessing Pages
    # ------------------------------------------------------------------
    def create_augmentation_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        back_btn = QPushButton("← Back to Preview")
        back_btn.setStyleSheet(self.get_button_style())
        back_btn.clicked.connect(self.switch_to_preview)
        layout.addWidget(back_btn)

        title = QLabel("🔄 Augmentation Tools")
        title.setStyleSheet(
            "color: white; font-size: 24px; font-weight: bold; margin: 20px;"
        )
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        options_layout = QHBoxLayout()
        aug_buttons = [
            ("Rotate", "Apply rotation augmentation"),
            ("Flip", "Apply horizontal/vertical flip"),
            ("Brightness", "Adjust brightness levels"),
            ("Scale", "Apply scaling augmentation"),
            ("Crop", "Apply random cropping"),
            ("Noise", "Add noise augmentation"),
        ]
        for name, tooltip in aug_buttons:
            btn = QPushButton(name)
            btn.setStyleSheet(self.get_button_style())
            btn.setToolTip(tooltip)
            btn.setFixedSize(120, 50)
            btn.clicked.connect(lambda checked, n=name: self.apply_augmentation(n))
            options_layout.addWidget(btn)

        layout.addLayout(options_layout)
        layout.addStretch()
        return page

    # ------------------------------------------------------------------
    # Style Helpers
    # ------------------------------------------------------------------
    def get_button_style(self):
        return """
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                color: white;
                border-radius: 5px;
                font-size: 12px;
                padding: 5px 10px;
            }
            QPushButton:hover { background-color: #3E3E5E; }
            QPushButton:pressed { background-color: #1E1E2E; }
        """

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def handle_imported_images(self, file_paths):
        print(f"🖼️ Importing {len(file_paths)} images")
        self.dataset.add_images(file_paths)

        # Update Preview Panel
        self.preview_panel.load_thumbnails()

        # ✅ Update Annotate Page
        self.annotation_page.load_images_from_dataset(self.dataset.get_all_images())

        # Switch to Preview (Index 2)
        self.switch_to_preview()
        
        # Notify user
        self.toasts.show(f"✅ Successfully imported {len(file_paths)} images")
        print("✅ Images successfully imported")
        # ---- Setup Annotation Store ----
        imgs = self.dataset.get_all_images()
        if imgs:
            # If single image, use its directory; if multiple, use common folder
            if len(imgs) == 1:
                dataset_root = os.path.dirname(imgs[0])
            else:
                dataset_root = os.path.commonpath(imgs)

            # ✅ Put all annotation files in a dedicated "annotations" folder
            project_root = dataset_root  # (or walk up one level if you prefer)
            annotations_dir = os.path.join(project_root, "annotations")
            os.makedirs(annotations_dir, exist_ok=True)

            save_path = os.path.join(annotations_dir, "et_annotations.json")
            print(f"💾 Saving annotations to: {save_path}")

            if not self.annotation_store:
                # create or load store
                self.annotation_store = AnnotationStore(save_path)

                # give AnnotatePage access to it
                self.annotation_page.set_annotation_store(self.annotation_store)

            # load any saved annotations into memory
            self.annotation_page.load_existing_annotations()

    def switch_to_preview(self):
        self.page_layout.setCurrentIndex(2) # 2 = Preview Page
        self.toolbar.setVisible(True)

    def switch_to_annotate(self):
        if self.dataset.get_image_count() == 0:
            QMessageBox.warning(self, "No Images", "Please import images first!")
            return
        self.page_layout.setCurrentIndex(3)

    def switch_to_augment(self):
        if self.dataset.get_image_count() == 0:
            QMessageBox.warning(self, "No Images", "Please import images first!")
            return
        self.page_layout.setCurrentIndex(4)

    def switch_to_preprocess(self):
        if self.dataset.get_image_count() == 0:
            QMessageBox.warning(self, "No Images", "Please import images first!")
            return
        self.page_layout.setCurrentIndex(5)

    def switch_to_conveyor(self):  # ✅ NEW
        self.page_layout.setCurrentIndex(6)

    def switch_to_export(self):
        self.page_layout.setCurrentIndex(7)

    # ------------------------------------------------------------------
    # Toolbar Actions
    # ------------------------------------------------------------------
    def undo_action(self):
        if not self.history.can_undo():
            self.toasts.show_toast("Nothing to undo!", duration=2000)
            return
        self.history.undo()

    def redo_action(self):
        if not self.history.can_redo():
            self.toasts.show_toast("Nothing to redo!", duration=2000)
            return
        self.history.redo()

    def import_more_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Import More Images", "", "Images (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        if not files:
            return

        added = list(files)

        def _refresh():
            self.preview_panel.load_thumbnails()
            self.annotation_page.load_images_from_dataset(self.dataset.get_all_images())

        def _do():
            self.dataset.add_images(added)
            _refresh()

        def _undo():
            self.dataset.remove_images(added)
            _refresh()

        from utils.history_manager import Action

        self.history.push(
            Action(
                description=f"Import {len(added)} images",
                do=_do,
                undo=_undo,
                cost=max(1, len(added) // 20),
            )
        )

    def export_project(self):
        if self.dataset.get_image_count() == 0:
            QMessageBox.warning(self, "Export", "No images to export!")
            return
        export_dir = QFileDialog.getExistingDirectory(self, "Select Export Directory")
        if export_dir:
            try:
                export_data = {
                    "project_name": "Roboflow_Clone_Project",
                    "images": self.dataset.get_all_images(),
                    "conveyor_images": self.conveyor_dataset.get_all_images(),  # ✅ include conveyor
                    "classes": self.class_manager.get_classes(),
                    "annotations": [],
                    "export_timestamp": str(__import__("datetime").datetime.now()),
                }
                export_file = os.path.join(export_dir, "project_export.json")
                with open(export_file, "w") as f:
                    json.dump(export_data, f, indent=2, default=str)
                QMessageBox.information(
                    self, "Export", f"Project exported to:\n{export_file}"
                )
            except Exception as e:
                QMessageBox.critical(
                    self, "Export Error", f"Failed to export:\n{str(e)}"
                )

    def apply_augmentation(self, aug_type):
        QMessageBox.information(
            self, "Augmentation", f"Applying {aug_type}...\n(Coming soon!)"
        )

    def apply_history_action(self, action, undo=True):
        action_type = action["type"]
        action_data = action["data"]
        if action_type == "add_annotation":
            annotation_id = action_data["annotation_id"]
            if undo:
                self.annotation_page.annotation_canvas.remove_annotation(annotation_id)
            else:
                annotation_data = action_data["annotation"]
                self.annotation_page.annotation_canvas.add_annotation_from_data(
                    annotation_data
                )

    # ------------------------------------------------------------------
    # Image Navigation
    # ------------------------------------------------------------------
    def show_image(self, index):
        self.current_image_index = index
        image_path = self.dataset.get_image(index)
        if image_path:
            self.annotation_page.update_image(
                self.current_image_index, image_path, self.dataset.get_image_count()
            )
            self.switch_to_annotate()

    def prev_image(self):
        if self.current_image_index > 0:
            self.current_image_index -= 1
            self.show_image(self.current_image_index)

    def next_image(self):
        if self.current_image_index < self.dataset.get_image_count() - 1:
            self.current_image_index += 1
            self.show_image(self.current_image_index)

    # ------------------------------------------------------------------
    # Keyboard Shortcuts
    # ------------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent):
        # 1) Global: Exit fullscreen with ESC
        if event.key() == Qt.Key.Key_Escape and self.isFullScreen():
            self.showNormal()
            return

        # 2) Global: Undo / Redo
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Z:
                self.undo_action()
                return
            if event.key() == Qt.Key.Key_Y:
                self.redo_action()
                return

        # 3) Optional: Toggle fullscreen with F11
        if event.key() == Qt.Key.Key_F11:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
            return

        # 4) Annotation-only navigation (Page 2)
        if self.page_layout.currentIndex() == 2:
            if event.key() == Qt.Key.Key_Left:
                self.prev_image()
                return
            if event.key() == Qt.Key.Key_Right:
                self.next_image()
                return

        if event.key() == Qt.Key.Key_Delete and self.page_layout.currentIndex() == 1:
            self.delete_selected_images()
            return
        # 5) Default handling
        super().keyPressEvent(event)

    def delete_selected_images(self):
        selected = self.preview_panel.selected_images()
        if not selected:
            QMessageBox.information(self, "Delete", "No images selected.")
            return

        from utils.trash_bin import TrashBin

        trash = TrashBin(project_root=self.dataset.get_project_root())
        trash_action = trash.create_remove_files_action(
            selected, description=f"Delete {len(selected)} images"
        )

        def _refresh():
            self.preview_panel.load_thumbnails()
            self.annotation_page.load_images_from_dataset(self.dataset.get_all_images())

        def _do_wrap():
            # move to trash (files)
            trash_action.do()
            # remove from dataset (in-memory)
            self.dataset.remove_images(selected)
            _refresh()

        def _undo_wrap():
            # restore from trash (files)
            trash_action.undo()
            # add back to dataset (in-memory)
            self.dataset.add_images(selected)
            _refresh()

        from utils.history_manager import Action as A

        self.history.push(
            A(
                description=f"Delete {len(selected)} images",
                do=_do_wrap,
                undo=_undo_wrap,
                cost=max(1, len(selected) // 20),
            )
        )
    def open_project_workspace(self, project_path):
        """Handle opening a project from the dashboard."""
        print(f"📂 Opening project: {project_path}")
        
        # 1. Clear current dataset
        self.dataset.clear()
        
        # 2. Load images from project folder
        # Check if there's a specific 'images' subfolder, otherwise use root
        image_dir = os.path.join(project_path, "images")
        if not os.path.exists(image_dir):
            image_dir = project_path
            
        self.dataset.import_folder(image_dir)
        
        # 3. Show Toolbar & Update Title
        self.toolbar.setVisible(True)
        self.setWindowTitle(f"{APP_NAME} - {os.path.basename(project_path)}")

        # 4. Initialize Annotation Store
        # ✅ Fix: Ensure store is created so saving works!
        annotations_dir = os.path.join(project_path, "annotations")
        os.makedirs(annotations_dir, exist_ok=True)
        save_path = os.path.join(annotations_dir, "et_annotations.json")
        
        print(f"💾 Setting up annotation store at: {save_path}")
        self.annotation_store = AnnotationStore(save_path)
        
        # Link to pages
        self.annotation_page.set_annotation_store(self.annotation_store)
        if hasattr(self, "augmentation_page"):
            self.augmentation_page.annotation_store = self.annotation_store

        # 5. Refresh Annotate Page Content
        # ✅ Fix: Load images and annotations into UI
        self.annotation_page.load_images_from_dataset(self.dataset.get_all_images())
        self.annotation_page.load_existing_annotations()
        
        # 6. Decide where to go based on content
        if self.dataset.get_image_count() > 0:
            # Images exist -> Go to Annotate Page
            self.switch_to_annotate()
            self.toasts.show(f"Project '{os.path.basename(project_path)}' Opened")
        else:
            # No images -> Go to Import Panel
            self.page_layout.setCurrentIndex(1) # Import Panel
            self.toasts.show(f"Project Opened. Please import images to start.")


