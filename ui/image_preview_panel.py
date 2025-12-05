from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QComboBox, QScrollArea, QGridLayout, QFrame, QMenu, QToolTip
)
from PyQt6.QtGui import QPixmap, QAction
from PyQt6.QtCore import Qt, QSize, QEvent
import os

THUMBNAIL_SIZE = QSize(120, 120)
BATCH_SIZE = 50


class ImagePreviewPanel(QWidget):
    def __init__(self, dataset, on_image_selected):
        super().__init__()
        self.dataset = dataset
        self.on_image_selected = on_image_selected
        self.current_batch = 0
        self.current_page = 0
        self.selected_images = set()

        main_layout = QVBoxLayout()

        # === Toolbar ===
        toolbar_layout = QHBoxLayout()
        self.lbl_folder = QLabel("Folder: None")
        self.lbl_count = QLabel("Images: 0")
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search images...")
        self.sort_dropdown = QComboBox()
        self.sort_dropdown.addItems(["Sort by Name", "Sort by Size", "Sort by Date"])
        self.filter_dropdown = QComboBox()
        self.filter_dropdown.addItems(["All", "Annotated", "Unannotated"])
        self.btn_refresh = QPushButton("Refresh")
        self.btn_delete = QPushButton("Delete Selected")

        toolbar_layout.addWidget(self.lbl_folder)
        toolbar_layout.addWidget(self.lbl_count)
        toolbar_layout.addWidget(self.search_bar)
        toolbar_layout.addWidget(self.sort_dropdown)
        toolbar_layout.addWidget(self.filter_dropdown)
        toolbar_layout.addWidget(self.btn_refresh)
        toolbar_layout.addWidget(self.btn_delete)

        # === Scroll Area ===
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.container = QWidget()
        self.grid_layout = QGridLayout(self.container)
        self.scroll_area.setWidget(self.container)

        # === Pagination ===
        pagination_layout = QHBoxLayout()
        self.btn_prev_page = QPushButton("Prev Page")
        self.btn_next_page = QPushButton("Next Page")
        self.page_label = QLabel("Page 1")
        for btn in [self.btn_prev_page, self.btn_next_page]:
            btn.setFixedSize(100, 30)
            btn.setStyleSheet("background:#2E2E3E; color:white; border:1px solid #5A5AFF;")

        pagination_layout.addStretch()
        pagination_layout.addWidget(self.btn_prev_page)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.btn_next_page)
        pagination_layout.addStretch()

        main_layout.addLayout(toolbar_layout)
        main_layout.addWidget(self.scroll_area)
        main_layout.addLayout(pagination_layout)
        self.setLayout(main_layout)

        # === Events ===
        self.search_bar.textChanged.connect(self.filter_images)
        self.btn_refresh.clicked.connect(self.reload_images)
        self.btn_delete.clicked.connect(self.delete_selected)
        self.sort_dropdown.currentIndexChanged.connect(self.sort_images)
        self.filter_dropdown.currentIndexChanged.connect(self.apply_filter)
        self.scroll_area.verticalScrollBar().valueChanged.connect(self.lazy_load)
        self.btn_prev_page.clicked.connect(self.prev_page)
        self.btn_next_page.clicked.connect(self.next_page)

    def update_folder_info(self, folder_name):
        self.lbl_folder.setText(f"Folder: {folder_name}")

    def load_thumbnails(self):
        """Initial load of thumbnails"""
        self.clear_grid()
        self.current_batch = 0
        self.lazy_load()

    def lazy_load(self):
        """Load images in batches when scrolling"""
        images = self.dataset.get_images()
        start = self.current_batch * BATCH_SIZE
        end = min(start + BATCH_SIZE, len(images))

        for i in range(start, end):
            image_path = images[i]
            self.add_thumbnail(image_path, i)

        self.current_batch += 1
        self.lbl_count.setText(f"Images: {len(images)}")

    def add_thumbnail(self, image_path, index):
        frame = QFrame()
        frame.setStyleSheet("background-color: #1E1E2E; border: 1px solid transparent;")
        frame.setFixedSize(140, 160)
        frame.setObjectName(image_path)

        layout = QVBoxLayout()

        thumb_label = QLabel()
        pixmap = QPixmap(image_path).scaled(THUMBNAIL_SIZE, Qt.AspectRatioMode.KeepAspectRatio)
        thumb_label.setPixmap(pixmap)
        thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Hover Preview
        thumb_label.installEventFilter(self)

        name_label = QLabel(f"{index + 1}: {os.path.basename(image_path)}")
        name_label.setStyleSheet("color: white; font-size: 10px;")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        frame.mousePressEvent = lambda e, p=image_path: self.handle_click(e, p, frame)
        frame.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        frame.customContextMenuRequested.connect(lambda pos, p=image_path: self.show_context_menu(p, pos))

        layout.addWidget(thumb_label)
        layout.addWidget(name_label)
        frame.setLayout(layout)

        row = (index // 6)
        col = (index % 6)
        self.grid_layout.addWidget(frame, row, col)

    def eventFilter(self, source, event):
        """Hover preview"""
        if event.type() == QEvent.Type.Enter and isinstance(source, QLabel):
            pixmap = source.pixmap()
            if pixmap:
                QToolTip.showText(event.globalPosition().toPoint(), "", source)
                preview = QPixmap(pixmap).scaled(300, 300, Qt.AspectRatioMode.KeepAspectRatio)
                source.setPixmap(preview)
        elif event.type() == QEvent.Type.Leave and isinstance(source, QLabel):
            img_path = source.parent().objectName()
            source.setPixmap(QPixmap(img_path).scaled(THUMBNAIL_SIZE, Qt.AspectRatioMode.KeepAspectRatio))
        return super().eventFilter(source, event)

    def handle_click(self, event, path, frame):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if path in self.selected_images:
                self.selected_images.remove(path)
                frame.setStyleSheet("background-color: #1E1E2E; border: 1px solid transparent;")
            else:
                self.selected_images.add(path)
                frame.setStyleSheet("background-color: #1E1E2E; border: 1px solid #5A5AFF;")
        else:
            self.on_image_selected(self.dataset.get_images().index(path))

    def show_context_menu(self, image_path, pos):
        menu = QMenu()
        delete_action = QAction("Delete", self)
        rename_action = QAction("Rename", self)
        open_action = QAction("Open in Explorer", self)
        tag_action = QAction("Add Tag", self)

        menu.addAction(delete_action)
        menu.addAction(rename_action)
        menu.addAction(open_action)
        menu.addAction(tag_action)

        delete_action.triggered.connect(lambda: self.dataset.delete_image(image_path))
        rename_action.triggered.connect(lambda: print(f"Rename {image_path}"))
        open_action.triggered.connect(lambda: os.startfile(os.path.dirname(image_path)))
        tag_action.triggered.connect(lambda: print(f"Add Tag for {image_path}"))

        menu.exec(self.mapToGlobal(pos))

    def filter_images(self):
        query = self.search_bar.text().lower()
        for i in range(self.grid_layout.count()):
            item = self.grid_layout.itemAt(i).widget()
            if query in os.path.basename(item.objectName()).lower():
                item.show()
            else:
                item.hide()

    def sort_images(self):
        criteria = self.sort_dropdown.currentText()
        self.dataset.sort_images(criteria)
        self.load_thumbnails()

    def apply_filter(self):
        filter_type = self.filter_dropdown.currentText()
        self.dataset.apply_filter(filter_type)
        self.load_thumbnails()

    def reload_images(self):
        self.load_thumbnails()

    def delete_selected(self):
        for img in list(self.selected_images):
            self.dataset.delete_image(img)
        self.selected_images.clear()
        self.load_thumbnails()

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.load_page()

    def next_page(self):
        if (self.current_page + 1) * BATCH_SIZE < len(self.dataset.get_images()):
            self.current_page += 1
            self.load_page()

    def load_page(self):
        """Manual page loading"""
        self.clear_grid()
        start = self.current_page * BATCH_SIZE
        end = min(start + BATCH_SIZE, len(self.dataset.get_images()))

        for i in range(start, end):
            image_path = self.dataset.get_images()[i]
            self.add_thumbnail(image_path, i)

        self.page_label.setText(f"Page {self.current_page + 1}")

    def clear_grid(self):
        for i in reversed(range(self.grid_layout.count())):
            self.grid_layout.itemAt(i).widget().deleteLater()


# ========================= FIXED PREVIEW PAGE =========================
class PreviewPage(QWidget):
    def __init__(self, dataset=None, parent=None):
        super().__init__(parent)
        self.dataset = dataset
        self.current_index = 73  # Example starting index
        self.total_images = 110  # Example total images

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Preview area
        self.image_container = QWidget()
        self.image_container.setStyleSheet("background-color: #1E1E2E;")
        main_layout.addWidget(self.image_container, stretch=1)

        # Add draggable image
        self.preview_image = DraggableImage(self.image_container)
        self.preview_image.setGeometry(100, 50, 400, 400)

        # Bottom navigation bar
        nav_container = QWidget()
        nav_layout = QHBoxLayout(nav_container)
        nav_layout.setContentsMargins(0, 10, 0, 10)
        nav_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_prev = QPushButton("◀")
        self.btn_prev.setFixedSize(40, 40)
        self.btn_prev.setStyleSheet("background-color: #2E2E3E; color: white; border-radius: 20px;")

        self.lbl_counter = QLabel(f"{self.current_index} / {self.total_images}")
        self.lbl_counter.setStyleSheet("color: white; font-size: 16px; margin: 0 15px;")

        self.btn_next = QPushButton("▶")
        self.btn_next.setFixedSize(40, 40)
        self.btn_next.setStyleSheet("background-color: #2E2E3E; color: white; border-radius: 20px;")

        nav_layout.addWidget(self.btn_prev)
        nav_layout.addWidget(self.lbl_counter)
        nav_layout.addWidget(self.btn_next)

        main_layout.addWidget(nav_container, alignment=Qt.AlignmentFlag.AlignBottom)

        # Connect buttons
        self.btn_prev.clicked.connect(self.go_prev)
        self.btn_next.clicked.connect(self.go_next)

    def go_prev(self):
        if self.current_index > 1:
            self.current_index -= 1
            self.update_counter()
            self.load_image(self.current_index)

    def go_next(self):
        if self.current_index < self.total_images:
            self.current_index += 1
            self.update_counter()
            self.load_image(self.current_index)

    def update_counter(self):
        self.lbl_counter.setText(f"{self.current_index} / {self.total_images}")

    def load_image(self, index):
        print(f"Loading image {index}")
        # Update preview image display if dataset is available
        if self.dataset:
            images = self.dataset.get_images()
            if 0 <= index < len(images):
                self.preview_image.setPixmap(QPixmap(images[index]))


# Draggable image widget
class DraggableImage(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPixmap(QPixmap("your_image.png"))
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #1E1E2E;")
        self.drag_start_pos = None

    def mousePressEvent(self, event):
        self.drag_start_pos = event.pos()

    def mouseMoveEvent(self, event):
        if self.drag_start_pos:
            delta = event.pos() - self.drag_start_pos
            self.move(self.x() + delta.x(), self.y())  # Horizontal move only
            self.drag_start_pos = event.pos()

    def mouseReleaseEvent(self, event):
        self.drag_start_pos = None
