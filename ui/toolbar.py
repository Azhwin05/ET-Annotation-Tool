import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QSpacerItem, QSizePolicy
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QSize, Qt, QTimer


class ToolBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(80)
        self.setStyleSheet("background-color: #1E1E2E;")
        self.active_button = None  # Track the currently active toggle button

        # === Base path for icons ===
        icon_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "assets", "icons")
        )

        # === Main layout ===
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 20, 0, 20)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

        # === Main Toolbar Buttons (Import & Delete Removed) ===
        self.btn_annotate = self.create_button(
            "Annotate", os.path.join(icon_dir, "annotate.png"), toggle=True
        )
        self.btn_preprocess = self.create_button(
            "Preprocessing", os.path.join(icon_dir, "preprocess.png"), toggle=True
        )
        self.btn_augment = self.create_button(
            "Augment", os.path.join(icon_dir, "augment.png"), toggle=True
        )
        self.btn_conveyor = self.create_button(
            "Conveyor Images", os.path.join(icon_dir, "conveyor.png"), toggle=True
        )
        self.btn_export = self.create_button(
            "Export Project", os.path.join(icon_dir, "export.png"), toggle=False
        )
        self.btn_add_images = self.create_button(
            "Add Images", os.path.join(icon_dir, "add_images.png"), toggle=False
        )
        self.btn_undo = self.create_button(
            "Undo", os.path.join(icon_dir, "undo.png"), toggle=False
        )
        self.btn_redo = self.create_button(
            "Redo", os.path.join(icon_dir, "redo.png"), toggle=False
        )

        # === Add buttons to layout (ordered & centered) ===
        layout.addWidget(self.btn_annotate, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.btn_preprocess, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.btn_augment, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.btn_conveyor, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.btn_export, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.btn_add_images, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.btn_undo, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.btn_redo, alignment=Qt.AlignmentFlag.AlignHCenter)

        # === Spacer to push Help button to bottom ===
        layout.addSpacerItem(
            QSpacerItem(
                20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding
            )
        )

        # === Help button at bottom ===
        self.btn_help_general = QPushButton()
        self.btn_help_general.setIcon(QIcon(os.path.join(icon_dir, "help.png")))
        self.btn_help_general.setIconSize(QSize(28, 28))
        self.btn_help_general.setFixedSize(60, 60)
        self.btn_help_general.setToolTip(
            "General Help - Instructions for using the tool"
        )
        self.btn_help_general.setStyleSheet(
            """
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #2E2E3E;
            }
            QPushButton:pressed {
                background-color: #5A5AFF;
            }
        """
        )
        layout.addWidget(self.btn_help_general, alignment=Qt.AlignmentFlag.AlignHCenter)

        # === Finalize layout ===
        self.setLayout(layout)

        # === Connect toggle buttons ===
        self.btn_annotate.clicked.connect(
            lambda: self.set_active_button(self.btn_annotate)
        )
        self.btn_preprocess.clicked.connect(
            lambda: self.set_active_button(self.btn_preprocess)
        )
        self.btn_augment.clicked.connect(
            lambda: self.set_active_button(self.btn_augment)
        )
        self.btn_conveyor.clicked.connect(
            lambda: self.set_active_button(self.btn_conveyor)
        )

        # === Flash effect for non-toggle buttons ===
        flash_buttons = [self.btn_export, self.btn_add_images, self.btn_undo, self.btn_redo]
        for button in flash_buttons:
            button.clicked.connect(lambda checked, b=button: self.flash_button(b))

    # =======================================================
    # === Helper methods (unchanged)
    # =======================================================
    def create_button(self, tooltip, icon_path, toggle=False):
        """Create and style a toolbar button."""
        button = QPushButton()
        if os.path.exists(icon_path):
            button.setIcon(QIcon(icon_path))
        else:
            button.setText(tooltip[:2])  # fallback if icon missing

        button.setIconSize(QSize(32, 32))
        button.setToolTip(tooltip)
        button.setFixedSize(60, 60)
        button.setStyleSheet(self.get_button_style(False))
        button.toggle_button = toggle
        button.setCheckable(toggle)
        return button

    def set_active_button(self, button):
        """Highlight active toggle button."""
        if not getattr(button, "toggle_button", False):
            return
        if self.active_button and self.active_button != button:
            self.active_button.setChecked(False)
            self.active_button.setStyleSheet(self.get_button_style(False))
        button.setChecked(True)
        button.setStyleSheet(self.get_button_style(True))
        self.active_button = button

    def flash_button(self, button):
        """Flash non-toggle buttons temporarily."""
        original_style = self.get_button_style(False)
        button.setStyleSheet(self.get_button_style(True))
        QTimer.singleShot(200, lambda: button.setStyleSheet(original_style))

    def get_button_style(self, active):
        """Return style for active/inactive button."""
        if active:
            return """
                QPushButton {
                    background-color: #3A3A5C;
                    border: 2px solid #5A5AFF;
                    border-radius: 10px;
                    color: white;
                    font-weight: bold;
                }
            """
        else:
            return """
                QPushButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 10px;
                    color: white;
                }
                QPushButton:hover {
                    background-color: #2E2E3E;
                }
            """
