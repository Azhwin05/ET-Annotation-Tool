from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QFileDialog, QMessageBox, QInputDialog, QMenu
)
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QIcon
import os
from ui.export_page.export_manager import delete_version, rename_version, zip_version


class ExportVersionCard(QWidget):
    def __init__(self, version_info):
        super().__init__()
        self.version_info = version_info
        self.version_path = version_info.get("path", "")
        self.version_name = version_info.get("version", "")
        self.format = version_info.get("format", "")
        self.timestamp = version_info.get("timestamp", "")

        # ---- Dark Style ----
        self.setStyleSheet("""
            QWidget {
                background-color: #1E1E2A;
                border: 1px solid #35355A;
                border-radius: 10px;
                color: #EAEAF8;
            }
            QLabel {
                color: #EAEAF8;
                font-size: 13px;
            }
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 12px;
                color: white;
            }
            QPushButton:hover { background-color: #3E3E5E; }
        """)

        # ---- Layouts ----
        main = QVBoxLayout(self)
        main.setContentsMargins(10, 8, 10, 8)
        main.setSpacing(6)

        # Header row
        top = QHBoxLayout()
        self.title = QLabel(f"📁 {self.version_name} — {self.format}")
        self.title.setStyleSheet("font-weight: bold; color: #B0B0FF;")
        top.addWidget(self.title)
        top.addStretch()

        self.btn_download = QPushButton("Download")
        self.btn_download.clicked.connect(self.download_version)
        self.btn_edit = QPushButton("⋮")
        self.btn_edit.clicked.connect(self.show_options)
        self.btn_edit.setFixedWidth(30)

        top.addWidget(self.btn_download)
        top.addWidget(self.btn_edit)

        # Info below
        info = QLabel(f"🕓 {self.timestamp}\n📂 {self.version_path}")
        info.setStyleSheet("color: #C8C8C8; font-size: 12px;")

        main.addLayout(top)
        main.addWidget(info)

    # -----------------------------
    # Context Menu
    # -----------------------------
    def show_options(self):
        menu = QMenu(self)
        rename_action = menu.addAction("✏️ Rename Version")
        delete_action = menu.addAction("🗑️ Delete Version")
        action = menu.exec(self.btn_edit.mapToGlobal(QPoint(0, self.btn_edit.height())))

        if action == rename_action:
            self.rename_version()
        elif action == delete_action:
            self.delete_version()

    # -----------------------------
    # Core Actions
    # -----------------------------
    def rename_version(self):
     from PyQt6.QtWidgets import QInputDialog

    # --- Create input dialog manually ---
     dlg = QInputDialog(self.window())  # anchor to top-level window
     dlg.setWindowTitle("Rename Version")
     dlg.setLabelText("Enter new version name:")
     dlg.setTextValue(self.version_name)  # prefill old name

     dlg.setStyleSheet("""
        QInputDialog {
            background-color: #1E1E2E;
            color: white;
        }
        QLabel {
            color: #EAEAF8;
            font-size: 13px;
        }
        QLineEdit {
            background-color: #2E2E3E;
            border: 1px solid #5A5AFF;
            border-radius: 6px;
            padding: 5px;
            color: white;
        }
        QPushButton {
            background-color: #2E2E3E;
            border: 1px solid #5A5AFF;
            border-radius: 6px;
            padding: 5px 12px;
            color: white;
        }
        QPushButton:hover { background-color: #3E3E5E; }
    """)

    # --- Center it relative to main window ---
     dlg.adjustSize()
     main_window = self.window()  # get top-level window
     if main_window:
        parent_rect = main_window.frameGeometry()
        dlg.move(
            parent_rect.center().x() - dlg.width() // 2,
            parent_rect.center().y() - dlg.height() // 2
        )

     ok = dlg.exec()
     new_name = dlg.textValue()

     if ok and new_name.strip():
        new_path = rename_version(self.version_path, new_name.strip())
        self.show_centered_message("Renamed", f"Version renamed to {new_name}")
        self.title.setText(f"📁 {new_name} — {self.format}")
        self.version_path = new_path



    def delete_version(self):
        confirm = QMessageBox.question(
            self,
            "Delete Version",
            "Are you sure you want to delete this version?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            delete_version(self.version_path)
            self.setParent(None)
            self.deleteLater()
            self.show_centered_message("Deleted", "Version deleted successfully.")

    def download_version(self):
        dest = QFileDialog.getExistingDirectory(self, "Select Download Folder")
        if not dest:
            return
        zip_path = zip_version(self.version_path, dest)
        self.show_centered_message("Download Complete", f"✅ Dataset saved at:\n{zip_path}")

    # -----------------------------
    # Centered MessageBox Helper
    # -----------------------------
    def show_centered_message(self, title, text, icon=QMessageBox.Icon.Information):
     msg = QMessageBox(self.window())  # ✅ anchor to top-level window
     msg.setWindowTitle(title)
     msg.setText(text)
     msg.setIcon(icon)
     msg.setStyleSheet("""
        QMessageBox {
            background-color: #1E1E2E;
            color: white;
        }
        QLabel {
            color: #EAEAF8;
            font-size: 13px;
        }
        QPushButton {
            background-color: #2E2E3E;
            border: 1px solid #5A5AFF;
            border-radius: 6px;
            padding: 5px 12px;
            color: white;
        }
        QPushButton:hover { background-color: #3E3E5E; }
    """)

    # Show first (so it has a real size)
     msg.show()
     msg.repaint()  # ensure geometry is ready

    # ✅ Recalculate after show to get true width/height
     msg.adjustSize()
     app = msg.windowHandle()
     if self.window():
        parent_rect = self.window().frameGeometry()
        screen_center_x = parent_rect.center().x() - (msg.width() // 2)
        screen_center_y = parent_rect.center().y() - (msg.height() // 2)
        msg.move(int(screen_center_x), int(screen_center_y))

     msg.exec()
