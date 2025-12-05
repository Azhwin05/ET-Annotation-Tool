from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QCheckBox,
    QPushButton, QHBoxLayout, QSpacerItem, QSizePolicy, QFrame
)
from PyQt6.QtCore import Qt


class ExportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Export Project")
        self.setFixedSize(420, 320)
        self.setStyleSheet("""
            QDialog {
                background-color: #1E1E2E;
                color: white;
                border-radius: 10px;
            }
            QLabel {
                font-size: 20px;
                font-weight: bold;
                color: #E0E0FF;
            }
            QCheckBox {
                font-size: 15px;
                padding: 8px;
                spacing: 12px;
            }
            QCheckBox::indicator {
                width: 20px;
                height: 20px;
                border-radius: 4px;
                border: 2px solid #5A5AFF;
                background: transparent;
            }
            QCheckBox::indicator:checked {
                background: #5A5AFF;
            }
        """)

        layout = QVBoxLayout(self)

        # Title
        title = QLabel("Select Export Format(s)")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Divider line
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #5A5AFF; margin: 5px 0;")
        layout.addWidget(divider)

        # Checkboxes
        self.chk_yolo = QCheckBox("YOLO (Darknet/Ultralytics)")
        self.chk_voc = QCheckBox("Pascal VOC (XML)")
        self.chk_coco = QCheckBox("COCO JSON")
        self.chk_tfrecord = QCheckBox("TFRecord (TensorFlow)")
        self.chk_all = QCheckBox("All Formats")

        for chk in [self.chk_yolo, self.chk_voc, self.chk_coco, self.chk_tfrecord, self.chk_all]:
            layout.addWidget(chk)

        layout.addSpacerItem(QSpacerItem(20, 30, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # Buttons
        btn_layout = QHBoxLayout()
        self.btn_export = QPushButton("Export")
        self.btn_cancel = QPushButton("Cancel")

        self.btn_export.setStyleSheet(self.button_style())
        self.btn_cancel.setStyleSheet(self.button_style())

        btn_layout.addWidget(self.btn_export)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)

        # Connections
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_export.clicked.connect(self.accept)

    def button_style(self):
        return """
            QPushButton {
                background-color: #2E2E3E;
                border: 1px solid #5A5AFF;
                color: white;
                border-radius: 8px;
                font-size: 14px;
                padding: 6px 15px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #3E3E5E;
            }
            QPushButton:pressed {
                background-color: #1E1E2E;
            }
        """

    def get_selected_formats(self):
        if self.chk_all.isChecked():
            return ["YOLO", "VOC", "COCO", "TFRecord"]

        formats = []
        if self.chk_yolo.isChecked(): formats.append("YOLO")
        if self.chk_voc.isChecked(): formats.append("VOC")
        if self.chk_coco.isChecked(): formats.append("COCO")
        if self.chk_tfrecord.isChecked(): formats.append("TFRecord")
        return formats
