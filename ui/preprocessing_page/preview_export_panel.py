from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QScrollArea, QDialog
from PyQt6.QtGui import QPixmap, QWheelEvent
from PyQt6.QtCore import Qt


class ZoomableLabel(QLabel):
    """A QLabel that supports zooming & panning"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scale_factor = 1.0
        self.pixmap_original = None
        self.drag_pos = None

    def set_image(self, path):
        pix = QPixmap(path)
        if pix.isNull():
            return
        self.pixmap_original = pix

        # If inside scroll area, scale to fit
        parent = self.parent()
        if isinstance(parent, QScrollArea):
            target_size = parent.viewport().size() * 0.95
        else:
            target_size = self.size() * 0.95

        pix = pix.scaled(
            target_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.setPixmap(pix)
        self.adjustSize()

    def wheelEvent(self, event: QWheelEvent):
        if self.pixmap_original is None:
            return
        delta = 0.1 if event.angleDelta().y() > 0 else -0.1
        self.scale_factor = max(0.1, min(self.scale_factor + delta, 5.0))
        new_size = self.scale_factor * self.pixmap_original.size()
        scaled_pix = self.pixmap_original.scaled(
            new_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.setPixmap(scaled_pix)
        self.adjustSize()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self.drag_pos:
            diff = event.globalPosition().toPoint() - self.drag_pos
            scroll_area = self.parent()
            if isinstance(scroll_area, QScrollArea):   # ✅ check parent type
                scroll_area.horizontalScrollBar().setValue(
                    scroll_area.horizontalScrollBar().value() - diff.x()
                )
                scroll_area.verticalScrollBar().setValue(
                    scroll_area.verticalScrollBar().value() - diff.y()
                )
            self.drag_pos = event.globalPosition().toPoint()


class PreviewExportPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_page = parent   # keep reference to PreprocessingPage

        layout = QVBoxLayout(self)

        # Title
        preview_label = QLabel("Before vs After Preprocessing")
        preview_label.setStyleSheet("color: #CCCCCC; font-size: 14px; margin-bottom: 12px;")
        layout.addWidget(preview_label)

        # --- Navigation arrows ---
        nav_row = QHBoxLayout()
        self.btn_prev = QPushButton("◀")
        self.btn_next = QPushButton("▶")
        for b in (self.btn_prev, self.btn_next):
            b.setFixedSize(40, 30)
            b.setStyleSheet("background-color:#2E2E3E; color:white; border:1px solid #5A5AFF;")
        nav_row.addWidget(self.btn_prev)
        nav_row.addStretch(1)
        nav_row.addWidget(self.btn_next)
        layout.addLayout(nav_row)

        # Preview area (side-by-side before & after)
        hbox = QHBoxLayout()

        # Before image with scroll
        self.before_area = QScrollArea()
        self.before_area.setWidgetResizable(True)
        self.before_label = ZoomableLabel()
        self.before_area.setWidget(self.before_label)
        hbox.addWidget(self.before_area)

        # After image with scroll
        self.after_area = QScrollArea()
        self.after_area.setWidgetResizable(True)
        self.after_label = ZoomableLabel()
        self.after_area.setWidget(self.after_label)
        hbox.addWidget(self.after_area)

        layout.addLayout(hbox)

        # navigation arrows
        self.btn_prev.clicked.connect(self.show_prev_image)
        self.btn_next.clicked.connect(self.show_next_image)

        # store last processed results
        self.last_processed = {}   # {img_path: processed_img}
        self.image_paths = []      # list of image paths
        self.current_index = 0     # current index

        # full screen view on click
        self.before_label.mousePressEvent = lambda e: self.open_fullscreen(self.before_label.pixmap())
        self.after_label.mousePressEvent  = lambda e: self.open_fullscreen(self.after_label.pixmap())

    # called from PreprocessingPage after run_preprocessing
    def update_preview(self, before_path, after_path, processed_dict=None):
        if processed_dict:
            self.last_processed = processed_dict
            self.image_paths = list(processed_dict.keys())
            self.current_index = 0

        # Load first image into preview
        if before_path and after_path:
            self.before_label.set_image(before_path)
            self.after_label.set_image(after_path)

    def show_image(self, index):
        if not self.image_paths:
            return
        index = max(0, min(index, len(self.image_paths) - 1))
        self.current_index = index
        before_path = self.image_paths[index]
        after_img = self.last_processed[before_path]

        # save temp processed image for preview
        temp_after = "temp_after_preview.jpg"
        import cv2
        cv2.imwrite(temp_after, after_img)

        self.before_label.set_image(before_path)
        self.after_label.set_image(temp_after)

    def show_prev_image(self):
        if self.current_index > 0:
            self.show_image(self.current_index - 1)

    def show_next_image(self):
        if self.current_index < len(self.image_paths) - 1:
            self.show_image(self.current_index + 1)

    def open_fullscreen(self, pixmap):
        if pixmap is None:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Image Viewer")
        dlg.resize(900, 700)

        scroll = QScrollArea(dlg)
        lbl = ZoomableLabel()
        lbl.pixmap_original = pixmap               # store original
        scaled = pixmap.scaled(
            dlg.size() * 0.95,   # scale to ~95% of scroll area
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        lbl.setPixmap(scaled)
        lbl.adjustSize()

        scroll.setWidget(lbl)

        lay = QVBoxLayout(dlg)
        lay.addWidget(scroll)
        dlg.exec()
