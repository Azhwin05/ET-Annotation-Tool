import os, json, time
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QPushButton,
    QLabel,
    QGraphicsView,
    QGraphicsScene,
    QColorDialog,
    QListWidgetItem,
    QMessageBox,
    QMenu,
    QInputDialog,
    QStackedWidget,
    QGridLayout,
    QScrollArea,
    
)
from PyQt6.QtWidgets import QGraphicsItemGroup, QGraphicsRectItem, QGraphicsPolygonItem
from PyQt6.QtWidgets import QGraphicsItemGroup
from PyQt6.QtCore import Qt, QRect, QPointF
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QAbstractItemView
from PyQt6.QtGui import (
    QColor,
    QPixmap,
    QPainter,
    QConicalGradient,
    QWheelEvent,
    QPen,
    QPolygonF,
    QFont,
    QFontMetrics,
    QIcon,
    QShortcut,
    QKeySequence,
)
from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QComboBox
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtWidgets import QApplication
from ui.annotate_page.annotation_canvas import AnnotationCanvas
from ui.annotate_page.tools.pencil_tool import PencilTool
from ui.annotate_page.tools.ai_tool_backend import AIToolBackend
from PyQt6.QtWidgets import QGraphicsItemGroup, QGraphicsRectItem
from utils.annotation_store import AnnotationStore
from utils.annotation_store import AUTOSAVE_PATH

from copy import deepcopy
from utils.annotation_store import load_progress, save_progress
from PyQt6.QtWidgets import QSizePolicy
try:
    from utils.history_manager import Action  # your existing Action class
except Exception:
    Action = None

# ⬇️ add to your PyQt6 widgets import list
from PyQt6.QtWidgets import QSpinBox

# ⬇️ add this new backend import (keep your existing ones)
from ui.annotate_page.tools.autodetect_backend import (
    build_background_lab_range,
    run_autodetect_on_images,
)
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QPen
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtWidgets import QGraphicsItemGroup


# -----------------------------
# Circular Progress Indicator
# -----------------------------
class CircularProgress(QWidget):
    def __init__(self, parent=None, image_paths=None):
        super().__init__(parent)
        self.value = 0
        self.setFixedSize(100, 100)
        if image_paths:
            print("Images passed but image_list is handled in AnnotatePage")

    def setValue(self, value):
        self.value = value
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(50, 50, 70))
        painter.drawEllipse(rect)

        gradient = QConicalGradient(rect.center().x(), rect.center().y(), -90)
        gradient.setColorAt(0.0, QColor("#5A5AFF"))
        gradient.setColorAt(1.0, QColor("#5A5AFF"))

        pen = painter.pen()
        pen.setWidth(6)
        pen.setColor(QColor("#5A5AFF"))
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        painter.drawArc(
            rect.adjusted(5, 5, -5, -5),
            90 * 16,
            int(-self.value * 360 * 16 / 100),
        )

        painter.setPen(Qt.GlobalColor.white)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{self.value}%")


# -----------------------------
# Zoomable Graphics View
# -----------------------------
class ZoomableGraphicsView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self.zoom_factor = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 10.0
        self.zoom_step = 0.1

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            angle = event.angleDelta().y()
            if angle > 0:
                self.zoom_in()
            else:
                self.zoom_out()
        else:
            super().wheelEvent(event)

    def zoom_in(self):
        if self.zoom_factor < self.max_zoom:
            self.zoom_factor += self.zoom_step
            self.scale(1 + self.zoom_step, 1 + self.zoom_step)

    def zoom_out(self):
        if self.zoom_factor > self.min_zoom:
            self.zoom_factor -= self.zoom_step
            self.scale(1 / (1 + self.zoom_step), 1 / (1 + self.zoom_step))

    def zoom_reset(self):
        self.resetTransform()
        self.zoom_factor = 1.0

    def zoom_fit(self):
        if self.scene() and self.scene().items():
            self.fitInView(
                self.scene().itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio
            )
            self.zoom_factor = self.transform().m11()

    def get_zoom_percentage(self):
        return int(self.zoom_factor * 100)


# -----------------------------
# Annotate Page
# -----------------------------

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QPushButton,
    QLabel,
    QGraphicsView,
    QGraphicsScene,
    QColorDialog,
    QListWidgetItem,
    QMessageBox,
    QMenu,
    QInputDialog,
    QStackedWidget,
    QGridLayout,
    QScrollArea,
    QSpinBox,
)
from PyQt6.QtCore import Qt, QRect, QPointF
from PyQt6.QtGui import (
    QColor,
    QPixmap,
    QPainter,
    QConicalGradient,
    QWheelEvent,
    QPen,
    QPolygonF,
    QFont,
    QFontMetrics,
)

from ui.annotate_page.annotation_canvas import AnnotationCanvas
from ui.annotate_page.tools.pencil_tool import PencilTool
from ui.annotate_page.tools.circle_tool import CircleTool  # ✅ NEW
from ui.annotate_page.tools.ai_tool_backend import AIToolBackend
from ui.annotate_page.tools.autodetect_backend import (
    build_background_lab_range,
    run_autodetect_on_images,
)


# -----------------------------
# Circular Progress Indicator
# -----------------------------
class CircularProgress(QWidget):
    def __init__(self, parent=None, image_paths=None):
        super().__init__(parent)
        self.value = 0
        self.setFixedSize(60, 60)

    def setValue(self, value):
        self.value = value
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(50, 50, 70))
        painter.drawEllipse(rect)

        pen = painter.pen()
        pen.setWidth(6)
        pen.setColor(QColor("#5A5AFF"))
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        painter.drawArc(
            rect.adjusted(5, 5, -5, -5),
            90 * 16,
            int(-self.value * 360 * 16 / 100),
        )

        painter.setPen(Qt.GlobalColor.white)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{self.value}%")


# -----------------------------
# Zoomable Graphics View
# -----------------------------
class ZoomableGraphicsView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self.zoom_factor = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 10.0
        self.zoom_step = 0.1
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(720)

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            angle = event.angleDelta().y()
            if angle > 0:
                self.zoom_in()
            else:
                self.zoom_out()
        else:
            super().wheelEvent(event)

    def zoom_in(self):
        if self.zoom_factor < self.max_zoom:
            self.zoom_factor += self.zoom_step
            self.scale(1 + self.zoom_step, 1 + self.zoom_step)

    def zoom_out(self):
        if self.zoom_factor > self.min_zoom:
            self.zoom_factor -= self.zoom_step
            self.scale(1 / (1 + self.zoom_step), 1 / (1 + self.zoom_step))

    def zoom_reset(self):
        self.resetTransform()
        self.zoom_factor = 1.0

    def zoom_fit(self):
        if self.scene() and self.scene().items():
            self.fitInView(
                self.scene().itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio
            )
            self.zoom_factor = self.transform().m11()

    def get_zoom_percentage(self):
        return int(self.zoom_factor * 100)


# -----------------------------
# Annotate Page
# -----------------------------
class AnnotatePage(QWidget):
    def __init__(
        self,
        dataset=None,
        history_manager=None,
        class_manager=None,
        prev_image=None,
        next_image=None,
    ):
        super().__init__()

        self.dataset = dataset
        self.history_manager = history_manager
        self.class_manager = class_manager
        self.prev_image_cb = prev_image
        self.next_image_cb = next_image

        self.current_image_path: str | None = None
        self.annotations: dict[str, list[dict]] = {}
        self.review_thumbs = []
        self.annotation_store: AnnotationStore | None = None
        # ✅ Always use autosave as main annotation store (isolated from augmentation)
        self.annotation_store = AnnotationStore(os.path.join("pipelines", "autosave", "autosave.json"))
        print("🔒 AnnotatePage using autosave annotation store only (no augmentation link).")

        self.setStyleSheet("background-color: #1E1E2E; color: white;")
        main_layout = QHBoxLayout(self)
        from PyQt6.QtCore import QTimer
        import json, time

        self.autosave_timer = QTimer(self)
        self.autosave_timer.timeout.connect(self.autosave_project)
        self.autosave_timer.start(3 * 60 * 1000)  # 3 minutes

        from PyQt6.QtWidgets import QMenuBar
        from PyQt6.QtGui import QAction

        # --- Menu Bar ---

        # -----------------------------
        # Left Panel
        # -----------------------------
        left_panel = QVBoxLayout()
        self.image_list = QListWidget()
        self.image_list.setFixedWidth(180)
        self.image_list.setStyleSheet(
            "background-color: #2E2E3E; border: none; color: white; font-size: 12px;"
        )

        self.add_class_btn = QPushButton("Add Class +")
        self.add_class_btn.setStyleSheet(
            "background-color: #3A3A5C; border: 1px solid #5A5AFF; "
            "border-radius: 5px; height: 28px; font-size: 12px;"
        )
        self.add_class_btn.clicked.connect(self.add_class)
        top_buttons_layout = QHBoxLayout()

        # Load Empty Conveyor button
        self.btn_load_empty = QPushButton("Load Empty Conveyor")
        self.btn_load_empty.setStyleSheet(
            "background-color: #3A3A5C; border: 1px solid #5A5AFF; "
            "border-radius: 5px; height: 28px; font-size: 12px;"
        )
        self.btn_load_empty.clicked.connect(self.load_empty_conveyor_images)

        # Put them side by side

        top_buttons_layout.addWidget(self.btn_load_empty)

        left_panel.addLayout(top_buttons_layout)

        self.class_list = QVBoxLayout()
        class_container = QWidget()
        class_container.setLayout(self.class_list)

        left_panel.addWidget(QLabel("Image Details"))
        left_panel.addWidget(self.image_list)
        left_panel.addWidget(self.add_class_btn)
        left_panel.addWidget(QLabel("Classes"))
        left_panel.addWidget(class_container)

        # -----------------------------
        # Workspace (Tabs)
        # -----------------------------
        workspace_container = QVBoxLayout()

        self.tab_buttons = []
        tab_names = ["All", "Review Later", "Unlabelled"]
        tab_bar = QHBoxLayout()
        for idx, name in enumerate(tab_names):
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setFixedHeight(26)
            btn.setStyleSheet(
                """ 
                QPushButton {
                    background-color: #2E2E3E;
                    border: 1px solid #5A5AFF;
                    border-radius: 5px;
                    color: white;
                    padding: 4px 10px;
                    font-size: 12px;
                }
                QPushButton:checked {
                    background-color: #5A5AFF;
                    color: black;
                }
            """
            )
            btn.clicked.connect(lambda _, i=idx: self.switch_tab(i))
            self.tab_buttons.append(btn)
            tab_bar.addWidget(btn)
        workspace_container.addLayout(tab_bar)

        self.stacked = QStackedWidget()

        # All tab
        self.page_all = QWidget()
        page_all_layout = QVBoxLayout(self.page_all)
        top_bar = QHBoxLayout()
        self.progress = CircularProgress()
        top_bar.addWidget(self.progress, alignment=Qt.AlignmentFlag.AlignCenter)

        # AutoDetect controls
        detect_controls = QHBoxLayout()
        self.spin_min_area = QSpinBox()
        self.spin_min_area.setRange(10, 50000)
        self.spin_min_area.setValue(500)
        self.spin_kernel_w = QSpinBox()
        self.spin_kernel_w.setRange(1, 50)
        self.spin_kernel_w.setValue(5)
        self.spin_kernel_h = QSpinBox()
        self.spin_kernel_h.setRange(1, 50)
        self.spin_kernel_h.setValue(5)
        btn_build_bg = QPushButton("⚙️ Build Background Model")
        btn_build_bg.clicked.connect(self.build_background_model)

        spin_style = """
       QSpinBox {
        background-color: #2E2E3E;
        color: white;
        border: 2px solid #5A5AFF;
        border-radius: 6px;
        font-size: 14px;
        padding: 4px 25px 4px 8px; /* space for arrows */
        min-width: 80px;
        min-height: 30px;
    }
      QSpinBox::up-button {
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 25px;
        height: 18px;
        background-color: #5A5AFF;
        border-left: 1px solid #444;
    }
    QSpinBox::up-button:hover {
        background-color: #7A7AFF;
    }
    QSpinBox::down-button {
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        width: 25px;
        height: 18px;
        background-color: #5A5AFF;
        border-left: 1px solid #444;
    }
    QSpinBox::down-button:hover {
        background-color: #7A7AFF;
    }
    QSpinBox::up-arrow, QSpinBox::down-arrow {
        width: 12px;
        height: 12px;
    }
"""
        self.spin_min_area.setStyleSheet(spin_style)
        self.spin_kernel_w.setStyleSheet(spin_style)
        self.spin_kernel_h.setStyleSheet(spin_style)

        btn_build_bg.setStyleSheet(
            "background-color:#2E2E3E; color:white; border:2px solid #5A5AFF; border-radius:6px; font-size:12px; padding:6px;"
        )

        detect_controls.addWidget(QLabel("Min Area:"))
        detect_controls.addWidget(self.spin_min_area)
        detect_controls.addWidget(QLabel("Kernel W:"))
        detect_controls.addWidget(self.spin_kernel_w)
        detect_controls.addWidget(QLabel("Kernel H:"))
        detect_controls.addWidget(self.spin_kernel_h)
        detect_controls.addWidget(btn_build_bg)

        top_bar.addLayout(detect_controls)

        nav_layout = QHBoxLayout()
        self.btn_prev = QPushButton("◀")
        self.lbl_image_counter = QLabel("0 / 0")
        self.btn_next = QPushButton("▶")
        self.btn_help = QPushButton("❓")  # ✅ moved here
        self.btn_help.setFixedSize(40, 40)
        self.btn_help.setToolTip("Help: How to use Annotate Page")
        self.btn_help.setStyleSheet(
            """
            QPushButton {
                background-color:#5A5AFF;
                color:white;
        font-weight:bold;
        border-radius:5px;
        font-size:14px;
            }
            QPushButton:hover { background-color:#7A7AFF; }
        """
        )
        self.btn_help.clicked.connect(self.show_help_annotate)

        for b in (self.btn_prev, self.btn_next):
            b.setFixedSize(35, 26)
            b.setStyleSheet(
                "background-color:#2E2E3E; border-radius: 5px; color:white;"
            )

        nav_layout.addStretch(1)
        nav_layout.addWidget(self.btn_prev)
        nav_layout.addWidget(self.lbl_image_counter)
        nav_layout.addWidget(self.btn_next)
        
        # ✅ Save Button
        self.btn_save = QPushButton("💾")
        self.btn_save.setFixedSize(35, 26)
        self.btn_save.setToolTip("Save Progress (Ctrl+S)")
        self.btn_save.setStyleSheet("background-color:#2E2E3E; border-radius: 5px; color:white;")
        self.btn_save.clicked.connect(lambda: self.save_project_progress(silent=False))
        nav_layout.addWidget(self.btn_save)

        nav_layout.addWidget(self.btn_help)  # ✅ placed after arrows

        # ✅ Ctrl+S Shortcut
        self.save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self.save_shortcut.activated.connect(lambda: self.save_project_progress(silent=False))

        self.btn_prev.clicked.connect(self.goto_prev_image)
        self.btn_next.clicked.connect(self.goto_next_image)
        top_bar.addLayout(nav_layout)
        page_all_layout.addLayout(top_bar)
        # --- Progress Tracker Row ---
        from utils.annotation_store import load_progress, save_progress

        progress_row = QHBoxLayout()
        self.progress_label = QLabel("Progress: 0 / 0 (0%)")
        self.progress_label.setStyleSheet("color: #B0B0FF; font-size: 12px;")

        self.btn_resume = QPushButton("⏩ Resume Last Session")
        self.btn_resume.setToolTip("Jump to the image where you last stopped annotating")
        self.btn_resume.setFixedHeight(28)
        self.btn_resume.clicked.connect(self.resume_last_annotation)
        self.btn_resume.setStyleSheet("""
            QPushButton {
                background-color: #2E2E3E;
                color: white;
                border: 1px solid #5A5AFF;
                border-radius: 6px;
                padding: 4px 10px;
    }
            QPushButton:hover { background-color: #3E3E5E; }
""")

        progress_row.addWidget(self.progress_label)
        progress_row.addStretch()
        progress_row.addWidget(self.btn_resume)

        page_all_layout.addLayout(progress_row)   # add below toolbar

        self.workspace = ZoomableGraphicsView()
        self.scene = QGraphicsScene()
        self.workspace.setScene(self.scene)
        self.workspace.setStyleSheet("background-color: #101020; border: none;")
        self.workspace.mousePressEvent = self.workspace_mousePressEvent
        self.workspace.mouseMoveEvent = self.workspace_mouseMoveEvent
        self.workspace.mouseReleaseEvent = self.workspace_mouseReleaseEvent
        page_all_layout.addWidget(self.workspace)

        # Review Later
        self.page_review = QWidget()
        review_layout = QHBoxLayout(self.page_review)
        self.class_summary_widget = QWidget()
        self.class_summary_widget.setStyleSheet(
            "background:#242438; border-right:1px solid #3A3A5C;"
        )
        self.class_summary = QVBoxLayout(self.class_summary_widget)
        review_layout.addWidget(self.class_summary_widget, 1)

        filter_bar = QHBoxLayout()
        filter_label = QLabel("Filter by Class:")
        filter_label.setStyleSheet("color: white; font-size: 12px; margin-right: 6px;")
        self.review_filter = QComboBox()
        self.review_filter.addItem("All Classes")
        self.review_filter.currentTextChanged.connect(self.filter_review_list)

        # Apply dark theme styling
        self.review_filter.setStyleSheet(
            """
            QComboBox {
                background-color: #2E2E3E;
                color: white;
                border: 1px solid #5A5AFF;
                border-radius: 5px;
                padding: 4px 10px;
                font-size: 12px;
                min-height: 24px;
            }
            QComboBox:hover {
                background-color: #3A3A5C;
            }
            QComboBox::drop-down {
                border-left: 1px solid #5A5AFF;
                width: 20px;
                background-color: #5A5AFF;
            }
            QComboBox::down-arrow {
                image: none;
            }
        """
        )

        filter_bar.addWidget(filter_label)
        filter_bar.addWidget(self.review_filter, 1)

        # --- Review list
        self.review_list = QListWidget()
        self.review_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.review_list.setIconSize(QSize(120, 120))
        self.review_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.review_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.review_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.review_list.customContextMenuRequested.connect(
            self.show_review_context_menu
        )

        # --- Right side layout (filter + list)
        right_side = QVBoxLayout()
        right_side.addLayout(filter_bar)
        right_side.addWidget(self.review_list, 1)

        review_layout.addLayout(right_side, 5)

        # Unlabelled
        # -----------------------------
        # Unlabelled Tab
        # -----------------------------
        # -----------------------------
        # Unlabelled Tab
        # -----------------------------
        self.page_unlabelled = QWidget()
        self.page_unlabelled_layout = QVBoxLayout(self.page_unlabelled)

        # Title
        self.page_unlabelled_layout.addWidget(QLabel("Unlabelled Images"))

        # --- Unlabelled list (like Review Later)
        self.unlabelled_list = QListWidget()
        self.unlabelled_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.unlabelled_list.setIconSize(QSize(120, 120))
        self.unlabelled_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.unlabelled_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )  # ✅ drag + multi-select
        self.unlabelled_list.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.unlabelled_list.customContextMenuRequested.connect(
            self.show_unlabelled_list_context_menu
        )

        self.page_unlabelled_layout.addWidget(self.unlabelled_list, 1)

        # Detection count at bottom
        self.unlabelled_count_label = QLabel("Total detections: 0")
        self.unlabelled_count_label.setStyleSheet("font-weight: bold; color: white;")
        self.page_unlabelled_layout.addWidget(self.unlabelled_count_label)

        self.page_unlabelled_layout.addWidget(self.unlabelled_count_label)

        self.stacked.addWidget(self.page_all)
        self.stacked.addWidget(self.page_review)
        self.stacked.addWidget(self.page_unlabelled)
        workspace_container.addWidget(self.stacked)

        # Bottom Toolbar
        # -----------------------------
        # Bottom Toolbar
        # -----------------------------
        bottom_toolbar = QHBoxLayout()

        # 💾 Save Pipeline Button (placed first)
        self.btn_save_pipeline = QPushButton("💾 Save Pipeline")
        self.btn_save_pipeline.setToolTip("Save annotation pipeline as versioned JSON")
        self.btn_save_pipeline.setFixedHeight(36)
        self.btn_save_pipeline.setStyleSheet(
            """
            QPushButton {
                background-color: #007BFF;
                color: white;
                font-weight: bold;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 13px;
    }
            QPushButton:hover { background-color: #0056b3; }
"""
        )
        self.btn_save_pipeline.clicked.connect(self.save_pipeline)
        bottom_toolbar.addWidget(self.btn_save_pipeline)

        # ✏️ Pencil / ⭕ Circle / 🤖 AI / ⚡ Auto Detect
        self.btn_pencil = QPushButton("Pencil Tool")
        self.btn_circle = QPushButton("Circle Tool")  # ✅ NEW
        self.btn_ai = QPushButton("AI Tool")
        self.btn_autodetect = QPushButton("Auto Detect All")
        for b in (self.btn_pencil, self.btn_circle, self.btn_ai, self.btn_autodetect):
            b.setFixedHeight(36)
            b.setStyleSheet(
                "background-color:#2E2E3E; border:1px solid #5A5AFF; "
                "border-radius:5px; color:white; font-size:12px;"
            )

        bottom_toolbar.addWidget(self.btn_pencil)
        bottom_toolbar.addWidget(self.btn_circle)  # ✅ NEW
        bottom_toolbar.addWidget(self.btn_ai)
        bottom_toolbar.addWidget(self.btn_autodetect)

        # Connect actions
        self.btn_pencil.clicked.connect(self.activate_pencil_tool)
        self.btn_circle.clicked.connect(self.activate_circle_tool)  # ✅ NEW
        self.btn_ai.clicked.connect(self.activate_ai_tool)
        self.btn_autodetect.clicked.connect(self.run_autodetect_all)

        # ✅ finally add to layout
        workspace_container.addLayout(bottom_toolbar)

        main_layout.addLayout(left_panel)
        main_layout.addLayout(workspace_container)

        # Tools
        self.annotation_canvas = AnnotationCanvas(
            self.history_manager, self.class_manager
        )
        self.scene.addWidget(self.annotation_canvas)

        self.pencil_tool = PencilTool(
            self.scene,
            self.get_active_class,
            self.get_class_color,
            self.on_finalize_pencil_box,
        )
        self.circle_tool = CircleTool(  # ✅ NEW
            self.scene,
            self.get_active_class,
            self.get_class_color,
            self.on_finalize_circle_box,
        )
        self.ai_tool = AIToolBackend(
            scene=self.scene, class_colors_getter=self.get_class_color
        )

        # Auto-detect state
        self.bg_lab_min = None
        self.bg_lab_max = None
        self.empty_conveyor_paths = []
        self.unlabelled_data = []

        self.active_tool = None
        self.pending_finalize = False  # ✅ Track first right-click finalize

        self.switch_tab(0)
        self.image_list.keyPressEvent = self.navigate_images
        self.image_list.itemClicked.connect(self.load_image)
        # -------------------------------------------------
# 🔁 AUTO-RESTORE from autosave_annotations.json only
# -------- -----------------------------------------
        # -------------------------------------------------
# ♻️ SINGLE AUTO-RESTORE LOGIC (from autosave only)
# -------------------------------------------------
        # -------------------------------------------------
# ♻️ SINGLE AUTO-RESTORE LOGIC (from autosave only)
# -------------------------------------------------
     
        # -------------------------------------------------
# ♻️ AUTO-RESTORE (from /pipelines/autosave/autosave_annotations.json only)
# -------------------------------------------------
        from utils.annotation_store import AUTOSAVE_PATH

        if os.path.exists(AUTOSAVE_PATH):
            try:
               
                with open(AUTOSAVE_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict) or "annotations" not in data:
                    print("⚠️ Invalid autosave file structure, ignoring...")
                    return

                anns = data.get("annotations", {})
                classes = data.get("classes", [])
                last_img = os.path.basename(data.get("last_image", ""))

                if anns:
                    reply = QMessageBox.question(
                        self,
                        "Resume Autosave Session?",
                        f"♻️ Found autosave with {len(anns)} images and {len(classes)} classes.\n"
                        f"Last annotated: {last_img}\n\nResume session?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    )

                    if reply == QMessageBox.StandardButton.Yes:
                        # Restore annotations and classes
                        self.annotations = anns

                        # Rebuild class buttons
                        while self.class_list.count():
                            item = self.class_list.takeAt(0)
                            w = item.widget()
                            if w:
                                w.deleteLater()

                        self.review_filter.clear()
                        self.review_filter.addItem("All Classes")

                        for cls in classes:
                            name = cls.get("name", "Unnamed")
                            color = cls.get("color", "#00FF00")
                            btn = QPushButton(name)
                            btn.setStyleSheet(f"background-color:{color}; border:none; padding:5px;")
                            btn.clicked.connect(lambda _, b=btn, c=color: self.set_active_class(b, c))
                            btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                            btn.customContextMenuRequested.connect(lambda pos, b=btn: self.show_class_menu(b, pos))
                            self.class_list.addWidget(btn)
                            self.review_filter.addItem(name)

                        # Restore active class
                        if classes:
                            self.active_class = classes[0]["name"]
                            self.active_color = QColor(classes[0]["color"])
                        else:
                            self.active_class, self.active_color = None, QColor("green")

                        QMessageBox.information(
                            self,
                            "Autosave Restored",
                            f"✅ Restored {len(anns)} annotated images and {len(classes)} classes.\n"
                            f"Autosave path:\n{AUTOSAVE_PATH}",
                        )
                        print(f"♻️ Autosave restored from {AUTOSAVE_PATH}")
            except Exception as e:
                print(f"⚠️ Failed to restore autosave: {e}")
        else:
            print("🟡 No autosave found under pipelines/autosave/")
        print("🧩 AnnotatePage running in isolated mode — Augmentation previews ignored.")



   

        
    # --- Optional: Check for autosave recovery ---
        

    # -----------------------------
    # Annotation Store Integration
    # -----------------------------
    def set_annotation_store(self, store: AnnotationStore):
        """Set the persistent annotation store."""
        self.annotation_store = store

    def load_existing_annotations(self):
        """Load saved annotations from store into memory."""
        if not self.annotation_store:
            return
        for i in range(self.image_list.count()):
            path = self.image_list.item(i).data(Qt.ItemDataRole.UserRole)
            saved = self.annotation_store.get_image_annotations(path)
            if saved:
                self.annotations[path] = saved

    def _persist_current_image(self):
        """Save current image annotations (raw, unscaled) with original size."""
        if not self.annotation_store or not self.current_image_path:
            return
        boxes = self.annotations.get(self.current_image_path, [])
        self.annotation_store.set_image_annotations(self.current_image_path, boxes)


    def set_active_tool_button(self, active_btn):
        all_btns = [self.btn_pencil, self.btn_circle, self.btn_ai, self.btn_autodetect]
        for btn in all_btns:
            if btn == active_btn:
                btn.setStyleSheet(
                    """
                    QPushButton {
                        background-color:#3A3A5C;
                        border: 2px solid #5A5AFF;
                        border-radius: 5px;
                        color: white;
                        font-size: 12px;
                        font-weight: bold;
                    }
                """
                )
            else:
                btn.setStyleSheet(
                    """
                    QPushButton {
                        background-color:#2E2E3E;
                        border:1px solid #5A5AFF;
                        border-radius:5px;
                        color:white;
                        font-size:12px;
                    }
                    QPushButton:hover {
                        background-color:#3E3E5E;
                    }
                """
                )

    # -----------------------------
    # Auto Detect Methods
    # -----------------------------
    def build_background_model(self):
        if not self.empty_conveyor_paths:
            QMessageBox.warning(
                self, "Background Model", "⚠️ Please load empty conveyor images first!"
            )
            return
        try:
            self.bg_lab_min, self.bg_lab_max = build_background_lab_range(
                self.empty_conveyor_paths
            )
            QMessageBox.information(
                self, "Background Model", "✅ LAB-based background model trained."
            )
        except Exception as e:
            QMessageBox.critical(self, "Background Model", f"❌ Failed: {e}")

    def show_help_annotate(self):
        """Show instructions for using Annotate Page"""
        help_text = (
            "📘 How to Use Annotate Page:\n\n"
            "1️⃣ Load Images:\n"
            "   • Use the left panel to load your dataset images.\n"
            "   • Optionally load empty conveyor images (for background).\n\n"
            "2️⃣ Tools:\n"
            "   • ✏️ Pencil Tool → Draw bounding boxes manually.\n"
            "   • 🤖 AI Tool → Left-click to detect/cycle, Right-click to confirm.\n"
            "   • ⚡ Auto Detect All → Requires background model, detects across all images.\n\n"
            "3️⃣ Tabs:\n"
            "   • All → Main workspace with images & tools.\n"
            "   • Review Later → Shows confirmed annotations (organized by class).\n"
            "   • Unlabelled → Shows detections that still need classification.\n\n"
            "4️⃣ Navigation:\n"
            "   • Use ◀ ▶ buttons or arrow keys to move between images.\n"
            "   • Zoom with Ctrl + Mouse Wheel.\n\n"
            "✅ Tip: Right-click on boxes to move/delete them.\n"
        )
        QMessageBox.information(self, "Annotate Page Help", help_text)

    def add_unlabelled_thumbnail(self, image_path: str, box: dict):
        thumb = self.build_unlabelled_tile_pixmap(image_path, box, tile_max=120)
        if thumb.isNull():
            return
        item = QListWidgetItem(QIcon(thumb), box.get("label", "unlabelled"))
        item.setData(Qt.ItemDataRole.UserRole, (image_path, box))
        self.unlabelled_list.addItem(item)

    def rebuild_unlabelled_list(self):
        self.unlabelled_list.clear()
        for path, box in self.unlabelled_data:
            self.add_unlabelled_thumbnail(path, box)
        # Update count
        self.unlabelled_count_label.setText(
            f"Total detections: {len(self.unlabelled_data)}"
        )

    def show_unlabelled_context_menu(self, pos):
        selected = self.unlabelled_list.selectedItems()
        if not selected:
            return

        menu = QMenu(self)

        # Move to class submenu
        move_menu = menu.addMenu("Move to Class")
        for i in range(self.class_list.count()):
            btn = self.class_list.itemAt(i).widget()
            if btn:
                action = move_menu.addAction(btn.text())
                action.triggered.connect(
                    lambda _, cls=btn.text(): self.move_selected_unlabelled_boxes(cls)
                )

        # Delete
        delete_action = menu.addAction("Delete")
        delete_action.triggered.connect(self.delete_selected_unlabelled_boxes)

        # Lookup (only works on the first selected)
        lookup_action = menu.addAction("Look Up")
        lookup_action.triggered.connect(
            lambda _, sel=selected[0]: self.lookup_unlabelled_image(
                *sel.data(Qt.ItemDataRole.UserRole)
            )
        )

        menu.exec(self.unlabelled_list.viewport().mapToGlobal(pos))

    def move_selected_unlabelled_boxes(self, class_name):
        selected = self.unlabelled_list.selectedItems()
        moved = 0
        for item in selected:
            image_path, box = item.data(Qt.ItemDataRole.UserRole)
            color = self.get_class_color(class_name)
            box["label"] = class_name
            box["color"] = color.name()
            box["source"] = "manual"

            # add to annotations
            # add to annotations only if not already present
            anns = self.annotations.setdefault(image_path, [])
            if box not in anns:
                anns.append(box)

            # remove from unlabelled
            self.unlabelled_data = [
                (p, b)
                for (p, b) in self.unlabelled_data
                if not (p == image_path and b == box)
            ]
            moved += 1

        self.rebuild_unlabelled_list()
        if self.stacked.currentIndex() == 1:  # if review tab open
            self.update_class_summary()

        QMessageBox.information(
            self, "Moved", f"✅ {moved} box(es) moved to '{class_name}'."
        )

    def delete_selected_unlabelled_boxes(self):
        selected = self.unlabelled_list.selectedItems()
        deleted = 0
        for item in selected:
            image_path, box = item.data(Qt.ItemDataRole.UserRole)

            # remove from unlabelled
            self.unlabelled_data = [
                (p, b)
                for (p, b) in self.unlabelled_data
                if not (p == image_path and b == box)
            ]

            # remove from annotations if present
            if image_path in self.annotations:
                try:
                    self.annotations[image_path].remove(box)
                except ValueError:
                    pass

            deleted += 1

        self.rebuild_unlabelled_list()
        if self.current_image_path and selected:
            self.update_image(
                self.image_list.currentRow(),
                self.current_image_path,
                self.image_list.count(),
            )
        self._persist_current_image()

        QMessageBox.information(self, "Deleted", f"🗑️ Deleted {deleted} box(es).")

    # -----------------------------
    # Navigation
    # -----------------------------
    def navigate_images(self, event):
        key = event.key()
        row = self.image_list.currentRow()
        if key == Qt.Key.Key_Up and row > 0:
            self.image_list.setCurrentRow(row - 1)
            self.load_image(self.image_list.item(row - 1))
        elif key == Qt.Key.Key_Down and row < self.image_list.count() - 1:
            self.image_list.setCurrentRow(row + 1)
            self.load_image(self.image_list.item(row + 1))
        else:
            super(QListWidget, self.image_list).keyPressEvent(event)

    def goto_prev_image(self):
        row = self.image_list.currentRow()
        if row > 0:
            self.image_list.setCurrentRow(row - 1)
            self.load_image(self.image_list.item(row - 1))

    def goto_next_image(self):
        row = self.image_list.currentRow()
        if row < self.image_list.count() - 1:
            self.image_list.setCurrentRow(row + 1)
            self.load_image(self.image_list.item(row + 1))

    # -----------------------------
    # Tabs
    # -----------------------------
    def switch_tab(self, index):
        self.stacked.setCurrentIndex(index)
        for i, btn in enumerate(self.tab_buttons):
            btn.setChecked(i == index)

        if index == 1:
            print("🔄 Switching to Review Later tab... rebuilding thumbnails")
            print("Current annotations:", self.annotations)

            # Clear QListWidget
            self.review_list.clear()

            # Re-add all thumbnails from annotations
            for path, boxes in self.annotations.items():
                for b in boxes:
                    if not isinstance(b, dict):
                        continue
                    if b.get("source") == "autodetect":
                        continue  # 🚫 skip autodetect/unlabelled
                    if b.get("source") == "autodetect":
                        continue
                    label = b.get("label", "unlabelled")
                    print(f"📌 Adding review thumbnail for {path}, label={b['label']}")
                    self.add_review_thumbnail(path, b)

            self.update_class_summary()

        if index == 2:
            self.rebuild_unlabelled_list()

            # Update total count
            self.unlabelled_count_label.setText(
                f"Total detections: {len(self.unlabelled_data)}"
            )

    # -----------------------------
    # Mouse Press (Pencil + AI)
    # -----------------------------
    def keyPressEvent(self, event):
        """Handle key events for tools (Undo, etc)."""
        if self.active_tool == self.pencil_tool and self.pencil_tool.is_drawing:
            if event.key() == Qt.Key.Key_Backspace or (
                event.key() == Qt.Key.Key_Z and event.modifiers() & Qt.KeyboardModifier.ControlModifier
            ):
                self.pencil_tool.remove_last_point()
                print("↩️ Removed last polygon point")
                return
            elif event.key() == Qt.Key.Key_Escape:
                self.pencil_tool._reset_state()
                self.pencil_tool.fresh_start = True
                print("❌ Cancelled polygon drawing")
                return

        super().keyPressEvent(event)

    def workspace_mousePressEvent(self, event):
        if self.stacked.currentIndex() != 0:
            return QGraphicsView.mousePressEvent(self.workspace, event)
        if not self.active_tool:
            return QGraphicsView.mousePressEvent(self.workspace, event)

        scene_pos = self.workspace.mapToScene(event.position().toPoint())

        # -----------------------------
        # Pencil Tool
        # -----------------------------
        if self.active_tool == self.pencil_tool:
            if event.button() == Qt.MouseButton.LeftButton:
                # start or drag
                if self.pencil_tool.mouse_press(scene_pos, event.button()):
                    return

            elif event.button() == Qt.MouseButton.RightButton:
                if self.pencil_tool.is_drawing:
                    # ✅ Finalize box
                    if self.pencil_tool.mouse_press(scene_pos, event.button()):
                        return  # consume event (don’t show context menu now)
                else:
                    # ✅ Not drawing → show context menu
                    return QGraphicsView.mousePressEvent(self.workspace, event)

        # -----------------------------
        # Circle Tool
        # -----------------------------
        elif self.active_tool == self.circle_tool:
            if event.button() == Qt.MouseButton.LeftButton:
                if self.circle_tool.mouse_press(scene_pos, event.button()):
                    return
            elif event.button() == Qt.MouseButton.RightButton:
                if self.circle_tool.is_drawing:
                    if self.circle_tool.mouse_press(scene_pos, event.button()):
                        return
                else:
                    return QGraphicsView.mousePressEvent(self.workspace, event)

        # -----------------------------
        # AI Tool
        # -----------------------------
        elif self.active_tool == self.ai_tool:
            if event.button() == Qt.MouseButton.LeftButton:
                if not self.ai_tool.ai_candidates:
                    if self.ai_tool.process_ai_click(scene_pos):
                        self.ai_tool.show_current_ai_candidate()
                else:
                    self.ai_tool.cycle_candidate()
                    self.ai_tool.show_current_ai_candidate()

            elif event.button() == Qt.MouseButton.RightButton:
                self.ai_tool.lock_current_candidate()
                poly = self.ai_tool.confirm_annotation()
                if poly:
                    xs = [p.x() for p in poly]
                    ys = [p.y() for p in poly]
                    label = (
                        self.active_class
                        if hasattr(self, "active_class")
                        else "unlabeled"
                    )
                    color = (
                        self.active_color.name()
                        if hasattr(self, "active_color")
                        else "#FF00FF"
                    )
                    box = {
                        "x": min(xs),
                        "y": min(ys),
                        "w": max(xs) - min(xs),
                        "h": max(ys) - min(ys),
                        "polygon": [(p.x(), p.y()) for p in poly],
                        "label": label,
                        "color": color,
                        "source": "ai",
                    }
                    self.on_finalize_ai_box(box)
                return

        # default fallthrough
        QGraphicsView.mousePressEvent(self.workspace, event)

    def workspace_mouseMoveEvent(self, event):
        if self.active_tool == self.circle_tool and self.circle_tool.is_drawing:
            scene_pos = self.workspace.mapToScene(event.position().toPoint())
            if self.circle_tool.mouse_move(scene_pos):
                return
        
        QGraphicsView.mouseMoveEvent(self.workspace, event)

    def workspace_mouseReleaseEvent(self, event):
        if self.active_tool == self.circle_tool and self.circle_tool.is_drawing:
            scene_pos = self.workspace.mapToScene(event.position().toPoint())
            if self.circle_tool.mouse_release(scene_pos, event.button()):
                return

        QGraphicsView.mouseReleaseEvent(self.workspace, event)

    # -----------------------------
    # Tool Toggles
    # -----------------------------
    def activate_pencil_tool(self):
        # 🚫 Block if no active class selected
        if not hasattr(self, "active_class") or not self.active_class:
            QMessageBox.warning(
                self,
                "No Class Selected",
                "⚠️ Please add/select a class before using the Pencil Tool.",
            )
            return

        if self.active_tool == self.pencil_tool:
            self.pencil_tool.deactivate()
            self.active_tool = None
            self.workspace.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            self.workspace.setCursor(Qt.CursorShape.OpenHandCursor)
            self.set_active_tool_button(None)
            QMessageBox.information(self, "Tool", "✏️ Pencil tool deactivated")
        else:
            self.pencil_tool.activate()
            self.circle_tool.deactivate()  # ✅ Ensure others inactive
            self.ai_tool.deactivate()
            self.active_tool = self.pencil_tool
            self.workspace.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.workspace.setCursor(Qt.CursorShape.CrossCursor)
            self.set_active_tool_button(self.btn_pencil)
            QMessageBox.information(self, "Tool", "✏️ Pencil tool activated")

    def activate_circle_tool(self):  # ✅ NEW
        # 🚫 Block if no active class selected
        if not hasattr(self, "active_class") or not self.active_class:
            QMessageBox.warning(
                self,
                "No Class Selected",
                "⚠️ Please add/select a class before using the Circle Tool.",
            )
            return

        if self.active_tool == self.circle_tool:
            self.circle_tool.deactivate()
            self.active_tool = None
            self.workspace.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            self.workspace.setCursor(Qt.CursorShape.OpenHandCursor)
            self.set_active_tool_button(None)
            QMessageBox.information(self, "Tool", "⭕ Circle tool deactivated")
        else:
            self.circle_tool.activate()
            self.pencil_tool.deactivate()
            self.ai_tool.deactivate()
            self.active_tool = self.circle_tool
            self.workspace.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.workspace.setCursor(Qt.CursorShape.CrossCursor)
            self.set_active_tool_button(self.btn_circle)
            QMessageBox.information(self, "Tool", "⭕ Circle tool activated")

    def activate_ai_tool(self):
        # 🚫 Block if no active class selected
        if not hasattr(self, "active_class") or not self.active_class:
            QMessageBox.warning(
                self,
                "No Class Selected",
                "⚠️ Please add/select a class before using the AI Tool.",
            )
            return

        if self.active_tool == self.ai_tool:
            self.ai_tool.clear_preview()
            self.active_tool = None
            self.workspace.setCursor(Qt.CursorShape.OpenHandCursor)
            self.set_active_tool_button(None)
            QMessageBox.information(self, "AI Tool", "🤖 AI Tool deactivated")
        else:
            self.ai_tool.set_active_class(self.get_active_class())
            self.active_tool = self.ai_tool
            self.pencil_tool.deactivate()
            self.circle_tool.deactivate()  # ✅ Ensure others inactive
            self.workspace.setCursor(Qt.CursorShape.CrossCursor)
            self.set_active_tool_button(self.btn_ai)
            QMessageBox.information(
                self,
                "AI Tool",
                "🤖 AI Tool activated\n• Left-click: detect/cycle\n• Right-click: confirm",
            )

    def activate_autodetect_ui(self):
        # bring user to the All tab (where the controls live)
        self.switch_tab(0)
        self.workspace.setCursor(Qt.CursorShape.ArrowCursor)
        self.active_tool = None
        self.set_active_tool_button(self.btn_autodetect)
        QMessageBox.information(
            self,
            "Auto Detect All",
            "1) Set Min Area & Kernel sizes\n"
            "2) Click “⚙️ Build Background” (empty-conveyor images)\n"
            "3) Click “⚡ Run Detect”",
        )

    def build_background_model(self):
        # You said you load empty conveyor images via a left-side icon.
        # Make sure that code fills self.empty_conveyor_paths with absolute paths.
        if not self.empty_conveyor_paths:
            QMessageBox.warning(
                self,
                "Background Model",
                "⚠️ Load empty conveyor images first (left panel icon).",
            )
            return
        try:
            self.bg_lab_min, self.bg_lab_max = build_background_lab_range(
                self.empty_conveyor_paths
            )
            QMessageBox.information(
                self,
                "Background Model",
                "✅ LAB background model trained successfully.",
            )
            print("✅ LAB model built:", self.bg_lab_min, self.bg_lab_max)
        except Exception as e:
            QMessageBox.critical(self, "Background Model", f"❌ Failed: {e}")

    def rebuild_unlabelled_grid(self):
        # clear current grid
        while self.unlabelled_grid.count():
            item = self.unlabelled_grid.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)

        # rebuild strictly from autodetect results
        for idx, (image_path, box) in enumerate(self.unlabelled_data):
            thumb = self.build_unlabelled_tile_pixmap(image_path, box, tile_max=120)
            if thumb.isNull():
                continue
            img_lbl = QLabel()
            img_lbl.setPixmap(thumb)
            img_lbl.setStyleSheet("border:1px solid #3A3A5C;")
            img_lbl.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            img_lbl.customContextMenuRequested.connect(
                lambda pos, path=image_path, b=box, w=img_lbl: self.show_unlabelled_context_menu(
                    pos, path, b, w
                )
            )
            img_lbl.mouseDoubleClickEvent = (
                lambda e, path=image_path, b=box: self.lookup_unlabelled_image(path, b)
            )
            r, c = divmod(idx, 10)
            self.unlabelled_grid.addWidget(img_lbl, r, c)

    def build_unlabelled_tile_pixmap(
        self, image_path: str, box: dict, tile_max=120
    ) -> QPixmap:
        src = QPixmap(image_path)
        if src.isNull():
            return QPixmap()

        x = max(0, int(box["x"]))
        y = max(0, int(box["y"]))
        w = max(1, int(box["w"]))
        h = max(1, int(box["h"]))
        rect = QRect(x, y, min(w, src.width() - x), min(h, src.height() - y))

        crop = src.copy(rect)
        painter = QPainter(crop)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # orange outline for unlabelled autodetect
        painter.setPen(QPen(QColor("orange"), 2))
        painter.drawRect(0, 0, crop.width() - 1, crop.height() - 1)

        # polygon overlay if present
        if box.get("polygon"):
            poly_local = QPolygonF(
                [QPointF(px - x, py - y) for px, py in box["polygon"]]
            )
            painter.setPen(QPen(QColor("orange"), 2))
            painter.drawPolyline(poly_local)

        # ❌ Removed the "unlabelled" text drawing
        painter.end()

        return crop.scaled(
            tile_max,
            tile_max,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def save_project(self):
        """Quick Save → writes current annotations into the active AnnotationStore file."""
        if not self.annotation_store:
            QMessageBox.warning(self, "Save", "⚠️ No active annotation store.")
            return
        try:
            self.annotation_store.save()
            QMessageBox.information(
                self, "Save", f"✅ Project saved at {self.annotation_store.save_path}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"❌ Failed: {e}")

    def save_project_as(self):
        """Save As → user picks a location to export annotations JSON."""
        if not self.annotation_store:
            QMessageBox.warning(self, "Save As", "⚠️ No active annotation store.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Project As", "", "JSON Files (*.json)"
        )
        if path:
            try:
                with open(path, "w") as f:
                    import json

                    json.dump(self.annotation_store.all(), f, indent=2)
                QMessageBox.information(self, "Save As", f"✅ Project saved to {path}")
            except Exception as e:
                QMessageBox.critical(self, "Save As Error", f"❌ Failed: {e}")

    def open_project(self):
        """Open an existing JSON annotations file and load it."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Project", "", "JSON Files (*.json)"
        )
        if path:
            try:
                import json

                with open(path, "r") as f:
                    data = json.load(f)
                # Replace in-memory annotations
                self.annotations = data.get("annotations", {})
                # --- Restore classes from saved pipeline ---
                classes = data.get("classes", [])
                if classes:
    # Clear existing class buttons
                    while self.class_list.count():
                        item = self.class_list.takeAt(0)
                        widget = item.widget()
                    if widget:
                            widget.deleteLater()

                    self.review_filter.clear()
                    self.review_filter.addItem("All Classes")

    # Recreate class buttons
                    for cls in classes:
                        name = cls.get("name", "unknown")
                        color_hex = cls.get("color", "#00FF00")
                        btn = QPushButton(name)
                        btn.setStyleSheet(f"background-color:{color_hex}; border:none; padding:5px;")
                        btn.clicked.connect(lambda _, b=btn, c=color_hex: self.set_active_class(b, c))
                        btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                        btn.customContextMenuRequested.connect(
                            lambda pos, b=btn: self.show_class_menu(b, pos)
        )
                        self.class_list.addWidget(btn)
                        self.review_filter.addItem(name)

    # Auto-select the first class if available
                        first_class = classes[0]
                        self.active_class = first_class.get("name", "")
                        self.active_color = QColor(first_class.get("color", "#00FF00"))
                        self.ai_tool.set_active_class(self.active_class)

                # Also replace in store if active
                if self.annotation_store:
                    self.annotation_store._data = data
                    self.annotation_store.save_path = path
                # --- Update classes too ---
                if "classes" in data:
                    # Clear existing layout widgets
                    while self.class_list.count():
                        item = self.class_list.takeAt(0)
                        widget = item.widget()
                        if widget:
                            widget.deleteLater()
                    # Rebuild buttons for each class
                    for cls in data["classes"]:
                        btn = QPushButton(cls["name"])
                        btn.setStyleSheet(
                            f"background-color:{cls['color']}; border:none; padding:5px;"
                        )
                        btn.clicked.connect(
                            lambda _, b=btn, c=cls["color"]: self.set_active_class(b, c)
                        )
                        self.class_list.addWidget(btn)
                QMessageBox.information(
                    self, "Open Project", f"✅ Loaded annotations from {path}"
                )
                # Refresh UI
                if self.current_image_path:
                    self.update_image(
                        self.image_list.currentRow(),
                        self.current_image_path,
                        self.image_list.count(),
                    )
            except Exception as e:
                QMessageBox.critical(self, "Open Error", f"❌ Failed to open: {e}")

    def change_theme(self):
        """Switch between light and dark themes."""
        choice = QMessageBox.question(
            self,
            "Theme Settings",
            "Switch to Light Theme?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if choice == QMessageBox.StandardButton.Yes:
            self.setStyleSheet("background-color: white; color: black;")
        else:
            self.setStyleSheet("background-color: #1E1E2E; color: white;")

    def set_light_theme(self):
        """Apply light theme to the app."""
        self.setStyleSheet("background-color: white; color: black;")
        QMessageBox.information(self, "Theme", "☀️ Light theme applied!")

    def set_dark_theme(self):
        """Apply dark theme to the app."""
        self.setStyleSheet("background-color: #1E1E2E; color: white;")
        QMessageBox.information(self, "Theme", "🌙 Dark theme applied!")

    def save_project_progress(self, silent=False):
        """💾 Save all annotations immediately."""
        if not self.annotation_store:
            return

        try:
            # 1. Sync current annotations to store
            self.annotation_store.set_all_annotations(self.annotations)
            
            # 2. Force save to disk
            self.annotation_store.force_save()
            
            # 3. Save progress (last image)
            if self.current_image_path:
                from utils.annotation_store import save_progress
                save_progress(
                    self.current_image_path,
                    self.image_list.count(),
                    len(self.annotations)
                )

            if not silent:
                from ui.widgets.toast import ToastManager
                # Try to find toast manager in main window
                parent = self.window()
                if hasattr(parent, "toasts"):
                    parent.toasts.show("✅ Progress Saved")
                else:
                    print("✅ Progress Saved")
                    
        except Exception as e:
            if not silent:
                QMessageBox.critical(self, "Save Error", f"Failed to save: {str(e)}")
            print(f"❌ Save failed: {e}")

    def autosave_project(self):
        """💾 Periodic auto-save for crash recovery (every 3 mins)."""
        self.save_project_progress(silent=True)



     

    # -----------------------------
    # Class helpers
    # -----------------------------
    def get_active_class(self):
        return getattr(self, "active_class", None)

    def get_class_color(self, label):
        return getattr(self, "active_color", QColor("magenta"))

    # -----------------------------
    # Draw on Scene
    # -----------------------------
    def redraw_box(self, box: dict):
        print(f"🎨 AnnotatePage: redraw_box called for {box.get('label')}")
        color = QColor(box.get("color", "green"))
        # -----------------------------
        # Draw Box (Rect / Polygon / Circle)
        # -----------------------------
        from PyQt6.QtWidgets import QGraphicsRectItem, QGraphicsPolygonItem, QGraphicsEllipseItem  # ✅ Added Ellipse
        from PyQt6.QtGui import QBrush

        rect_item = QGraphicsRectItem(box["x"], box["y"], box["w"], box["h"])
        
        poly_item = None
        if box.get("shape") == "circle":  # ✅ Handle Circle
            # We use the rect to define the ellipse
            poly_item = QGraphicsEllipseItem(box["x"], box["y"], box["w"], box["h"])
            # Hide the bounding box rect if we want only the circle, or keep it for selection
            # Let's make the rect transparent or just use it for selection
            rect_item.setPen(QPen(Qt.PenStyle.NoPen))
        elif box.get("polygon"):
            poly = QPolygonF([QPointF(px, py) for px, py in box["polygon"]])
            poly_item = QGraphicsPolygonItem(poly)
            # Make rect invisible but keep it for selection/bounds
            rect_item.setPen(QPen(Qt.PenStyle.NoPen))
        else:
            poly_item = None
            rect_item.setPen(QPen(color, 2))

        if poly_item:
            poly_item.setPen(QPen(color, 2))
            poly_item.setBrush(QBrush(color.lighter(150), Qt.BrushStyle.DiagCrossPattern))

        # Label Text
        label_items = []
        if "label" in box and box["label"]:
            label_text = str(box["label"])
            font = QFont("Arial", 10, QFont.Weight.Bold)
            fm = QFontMetrics(font)
            text_width = fm.horizontalAdvance(label_text) + 8
            text_height = fm.height() + 4

            # Background (yellow rectangle)
            bg_rect = self.scene.addRect(
                box["x"],
                box["y"] - text_height,
                text_width,
                text_height,
                QPen(Qt.PenStyle.NoPen),
                QColor(255, 255, 0, 200),
            )
            bg_rect.setZValue(5)

            # Text
            text_item = self.scene.addText(label_text, font)
            text_item.setDefaultTextColor(Qt.GlobalColor.black)
            text_item.setPos(box["x"] + 4, box["y"] - text_height)
            text_item.setZValue(10)

            label_items = [bg_rect, text_item]

        group = QGraphicsItemGroup()
        group.box_data = box  # store box data for reference
        group.rect_item = rect_item
        group.poly_item = poly_item

        group.addToGroup(rect_item)
        if poly_item:
            group.addToGroup(poly_item)
        
        for li in label_items:
            group.addToGroup(li)

        from PyQt6.QtWidgets import QGraphicsItem

        group.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)

        group.contextMenuEvent = lambda event, g=group: self.show_canvas_context_menu(
            event, g
        )
        
        # ✅ Special case: autodetect boxes → delete instantly everywhere
        if box.get("source") == "autodetect":

            def contextMenuEvent(event, g=group, b=box, p=self.current_image_path):
                menu = QMenu()
                delete_action = menu.addAction("Delete")

                def do_delete():
                    # Remove from annotations
                    if p in self.annotations and b in self.annotations[p]:
                        self.annotations[p].remove(b)
                    # Remove from unlabelled
                    self.unlabelled_data = [
                        (pp, bb)
                        for (pp, bb) in self.unlabelled_data
                        if not (pp == p and bb == b)
                    ]
                    # Remove from scene
                    self.scene.removeItem(g)
                    # Refresh unlabelled tab
                    self.rebuild_unlabelled_list()

                    QMessageBox.information(
                        self, "Deleted", "🗑️ Autodetect box deleted."
                    )

                delete_action.triggered.connect(do_delete)
                menu.exec(event.screenPos())

            group.contextMenuEvent = contextMenuEvent

        self.scene.addItem(group)
        return group

    def show_unlabelled_list_context_menu(self, pos):
        """Context menu for QListWidget in Unlabelled tab (supports multi-select)."""
        selected = self.unlabelled_list.selectedItems()
        if not selected:
            return

        menu = QMenu(self)

        # 1️⃣ Move to Class submenu
        move_menu = menu.addMenu("Move to Class")
        for i in range(self.class_list.count()):
            btn = self.class_list.itemAt(i).widget()
            if btn:
                action = move_menu.addAction(btn.text())
                action.triggered.connect(
                    lambda _, cls=btn.text(): self.move_selected_unlabelled_boxes(cls)
                )

        # 2️⃣ Delete option
        delete_action = menu.addAction("Delete")
        delete_action.triggered.connect(self.delete_selected_unlabelled_boxes)

        # 3️⃣ Look Up (only first selected item)
        lookup_action = menu.addAction("Look Up")
        lookup_action.triggered.connect(
            lambda _, sel=selected[0]: self.lookup_unlabelled_image(
                *sel.data(Qt.ItemDataRole.UserRole)
            )
        )

        # Show menu
        menu.exec(self.unlabelled_list.viewport().mapToGlobal(pos))

    def redraw_ai_box(self, box: dict):
        # Bounding box (magenta outline for AI)

        rect_item = self.scene.addRect(
            box["x"], box["y"], box["w"], box["h"], QPen(QColor("magenta"), 2)
        )
        rect_item.setZValue(1)
        label_text = box.get("label", "")
        print("🔎 Drawing label:", label_text, "at", box["x"], box["y"])
        # Draw label as a tag on top-left
        if "label" in box and box["label"]:
            label_text = str(box["label"])
            font = QFont("Arial", 10, QFont.Weight.Bold)
            fm = QFontMetrics(font)
            text_width = fm.horizontalAdvance(label_text) + 8
            text_height = fm.height() + 4

            # Background rect
            bg_rect = self.scene.addRect(
                box["x"],
                box["y"] - text_height,
                text_width,
                text_height,
                QPen(Qt.PenStyle.NoPen),
                QColor(255, 255, 0, 200),  # yellow background
            )
            bg_rect.setZValue(5)

            # Text
            text_item = self.scene.addText(label_text, font)
            text_item.setDefaultTextColor(Qt.GlobalColor.black)
            text_item.setPos(box["x"] + 4, box["y"] - text_height)
            text_item.setZValue(10)
            label_items = [bg_rect, text_item]

        group = QGraphicsItemGroup()
        group.box_data = box
        group.rect_item = rect_item
        group.label_items = label_items

        group.addToGroup(rect_item)
        for li in label_items:
            group.addToGroup(li)

        from PyQt6.QtWidgets import QGraphicsItem

        group.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)

        # Attach context menu (Delete only)
        def contextMenuEvent(event, g=group):
            menu = QMenu()
            delete_action = menu.addAction("Delete")
            delete_action.triggered.connect(
                lambda _, grp=g: self.delete_canvas_box(grp)
            )
            menu.exec(event.screenPos())

        group.contextMenuEvent = contextMenuEvent

        self.scene.addItem(group)
        return group

    # -----------------------------
    # Review tile
    # -----------------------------
    def build_review_tile_pixmap(
        self, image_path: str, box: dict, tile_max=120
    ) -> QPixmap:
        src = QPixmap(image_path)
        if src.isNull():
            return QPixmap()
        x = max(0, int(box["x"]))
        y = max(0, int(box["y"]))
        w = max(1, int(box["w"]))
        h = max(1, int(box["h"]))
        rect = QRect(x, y, min(w, src.width() - x), min(h, src.height() - y))
        crop = src.copy(rect)
        painter = QPainter(crop)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if box.get("source") == "ai":
            painter.setPen(QPen(QColor("magenta"), 2))
        else:
            painter.setPen(QPen(QColor("green"), 2))
        painter.drawRect(0, 0, crop.width() - 1, crop.height() - 1)

        # ✅ FIX: Correct polygon indentation
        if box.get("polygon"):
            cls_color = QColor(box["color"])
            poly_local = QPolygonF(
                [QPointF(px - x, py - y) for px, py in box["polygon"]]
            )
            painter.setPen(QPen(cls_color, 2))
            painter.drawPolyline(poly_local)

        font_size = max(12, tile_max // 10)
        painter.setFont(QFont("Arial", font_size, QFont.Weight.Bold))
        if box.get("source") == "ai":
            painter.setPen(QColor("yellow"))
        else:
            painter.setPen(QColor("white"))
        painter.drawText(5, font_size + 2, box["label"])
        painter.end()
        return crop.scaled(
            tile_max,
            tile_max,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    from PyQt6.QtGui import QIcon

    def add_review_thumbnail(self, image_path: str, box: dict):
        # Defensive check: ensure box is a dict
        if not isinstance(box, dict):
            return

        # 🚫 Skip unlabelled/autodetect boxes
        if box.get("source") == "autodetect" or box.get("label") == "unlabelled":
            return

        thumb = self.build_review_tile_pixmap(image_path, box, tile_max=120)
        if thumb.isNull():
            return
        item = QListWidgetItem(QIcon(thumb), f"{box['label']}")
        item.setData(Qt.ItemDataRole.UserRole, (image_path, box))
        self.review_list.addItem(item)

    def save_pipeline(self):
        """Save annotation pipeline (annotations + classes) as versioned JSON."""
        

        # ✅ Create annotation folder inside pipelines
        save_dir = os.path.join("pipelines", "annotation")
        os.makedirs(save_dir, exist_ok=True)

        # Versioning
        version_number = (
            len([f for f in os.listdir(save_dir) if f.endswith(".json")]) + 1
        )
        save_path = os.path.join(save_dir, f"ann_v{version_number}.json")

        # Collect annotation data
        data = {
            "version": f"ann_v{version_number}",
            "base_version": "Annotated Dataset",
            "annotations": self.annotations,
            "classes": [],
        }

        # ✅ Capture all class names + colors
        for i in range(self.class_list.count()):
            btn = self.class_list.itemAt(i).widget()
            if btn:
                style = btn.styleSheet()
                color = "#FFFFFF"
                if "background-color" in style:
                    try:
                        color = (
                            style.split("background-color:")[1].split(";")[0].strip()
                        )
                    except Exception:
                        pass
                data["classes"].append({"name": btn.text(), "color": color})

        # Save JSON
        with open(save_path, "w") as f:
            json.dump(data, f, indent=2)

        # ✅ Optional: Quick-save inside dataset folder for continuity
        if self.dataset and hasattr(self.dataset, "root_dir"):
            quick_copy = os.path.join(self.dataset.root_dir, "annotations_latest.json")
            with open(quick_copy, "w") as f:
                json.dump(data, f, indent=2)

        QMessageBox.information(
            self,
            "Annotation Pipeline Saved",
            f"✅ Annotation pipeline saved successfully!\n\nFile: {save_path}\n"
            f"Contains {len(data['annotations'])} annotated images and {len(data['classes'])} classes.",
        )

        print(f"💾 Annotation pipeline saved → {save_path}")
    # --- Progress Update ---
        from utils.annotation_store import save_progress
        current_index = getattr(self, "image_list", None).currentRow() if hasattr(self, "image_list") else 0
        total_images = self.image_list.count() if hasattr(self, "image_list") else 0
        completed = len([img for img in self.annotations.keys() if self.annotations[img]])
        current_img = self.image_list.item(current_index).data(Qt.ItemDataRole.UserRole) if self.image_list.count() > 0 else ""

        save_progress(current_img, total_images, completed)

        pct = int((completed / max(total_images, 1)) * 100)
        self.progress_label.setText(f"Progress: {completed} / {total_images} ({pct}%)")

    # -----------------------------
    # Class summary
    # -----------------------------
    def update_class_summary(self):
        while self.class_summary.count():
            item = self.class_summary.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
        counts = {}
        for boxes in self.annotations.values():
            for b in boxes:
                if not isinstance(b, dict):
                    continue
                counts[b["label"]] = counts.get(b["label"], 0) + 1
        for label, cnt in counts.items():
            line = QLabel(f"{label} ({cnt})")
            line.setStyleSheet("padding:6px 8px;")
            self.class_summary.addWidget(line)
        self.class_summary.addStretch(1)

    def refresh_review_grid(self):
        self.review_list.clear()
        self.review_thumbs.clear()

        for image_path, boxes in self.annotations.items():
            for box in boxes:
                self.add_review_thumbnail(image_path, box)

    # -----------------------------
    # Unlabelled tab
    # -----------------------------
    def populate_unlabelled_grid(self):
        # 🚫 Do nothing: Unlabelled tab disabled
        while self.unlabelled_grid.count():
            item = self.unlabelled_grid.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)

    def _refresh_after_change(self, image_path):
        """Refresh scene/UI after any mutation."""
        if self.current_image_path == image_path:
            self.update_image(
                self.image_list.currentRow(), image_path, self.image_list.count()
            )
        if self.stacked.currentIndex() == 1:  # Review Later tab
            self.refresh_review_grid()
            self.update_class_summary()
        # keep Unlabelled list in sync
        self.rebuild_unlabelled_list()
        self._persist_current_image()

    def _apply_remove_box(self, image_path, box_snapshot):
        """Remove a box (by identity or content) from annotations and from unlabelled_data if needed."""
        removed = False
        if image_path in self.annotations:
            anns = self.annotations[image_path]
            # try identity match first, then content
            for i, b in enumerate(anns):
                if b is box_snapshot or b == box_snapshot:
                    anns.pop(i)
                    removed = True
                    break

        # also prune from unlabelled_data if it exists there
        self.unlabelled_data = [
            (p, b)
            for (p, b) in self.unlabelled_data
            if not (p == image_path and (b is box_snapshot or b == box_snapshot))
        ]

        self._refresh_after_change(image_path)
        return removed

    def _apply_add_box(self, image_path, box_snapshot):
        """Add a copied box back to annotations; re-add to unlabelled list if appropriate."""
        box_copy = deepcopy(box_snapshot)
        self._safe_append_box(image_path, box_copy)


        # if it is an unlabelled/autodetect detection, also restore the unlabelled tile
        if (
            box_copy.get("source") == "autodetect"
            or box_copy.get("label") == "unlabelled"
        ):
            self.unlabelled_data.append((image_path, box_copy))

        self._refresh_after_change(image_path)

    def add_box_undoable(self, image_path, box):
        """
        Use this when you ADD a box (pencil/AI confirm).
        We assume you've already added `box` to self.annotations.
        """
        if not self.history_manager or not Action:
            return  # no history available; nothing else to do

        box_snap = deepcopy(box)  # capture state

        def _do():
            # redo should add it again (if undone)
            self._apply_add_box(image_path, box_snap)

        def _undo():
            self._apply_remove_box(image_path, box_snap)

        self.history_manager.push(
            Action(
                description=f"Add box ({box.get('label','')})",
                do=_do,
                undo=_undo,
                cost=1,
            )
        )

    def delete_box_undoable(self, image_path, box):
        """
        Use this when you DELETE a single box.
        This will delete now, and register undo to restore the box.
        """
        if not image_path or not box:
            return
        box_snap = deepcopy(box)

        # perform deletion immediately (so UI updates right away)
        self._apply_remove_box(image_path, box_snap)

        if self.history_manager and Action:

            def _do():
                self._apply_remove_box(image_path, box_snap)

            def _undo():
                self._apply_add_box(image_path, box_snap)

            self.history_manager.push(
                Action(
                    description=f"Delete box ({box.get('label','')})",
                    do=_do,
                    undo=_undo,
                    cost=1,
                )
            )

    def bulk_delete_undoable(self, image_path, boxes):
        """
        Delete many boxes at once (review/canvas multi-select) with a single undo step.
        """
        if not image_path or not boxes:
            return
        # snapshot each box
        snaps = [deepcopy(b) for b in boxes]

        # delete them now
        for snap in snaps:
            self._apply_remove_box(image_path, snap)

        if self.history_manager and Action:

            def _do():
                for snap in snaps:
                    self._apply_remove_box(image_path, snap)

            def _undo():
                for snap in snaps:
                    self._apply_add_box(image_path, snap)

            self.history_manager.push(
                Action(
                    description=f"Delete {len(snaps)} box(es)",
                    do=_do,
                    undo=_undo,
                    cost=max(1, len(snaps) // 10),
                )
            )

    def move_box_to_class_undoable(self, image_path, box, new_class, new_color_hex):
        """
        Record a class change as undoable.
        The actual mutation must already be done before you call this (we snapshot old values).
        """
        if not self.history_manager or not Action:
            return
        old_class = box.get("label")
        old_color = box.get("color")

        def _apply(label, color):
            box["label"] = label
            box["color"] = color
            # refresh thumbnails/scene if this image is open
            self._refresh_after_change(image_path)

        def _do():
            _apply(new_class, new_color_hex)

        def _undo():
            _apply(old_class, old_color)

        self.history_manager.push(
            Action(
                description=f"Change class: {old_class} → {new_class}",
                do=_do,
                undo=_undo,
                cost=1,
            )
        )
    def _safe_append_box(self, image_path, box):
        """Append box to annotations only if an identical one doesn't already exist."""
        anns = self.annotations.setdefault(image_path, [])
        
        # Defensive check: ensure anns is a list
        if not isinstance(anns, list):
            print(f"⚠️ Warning: Annotations for {image_path} was not a list. Resetting.")
            self.annotations[image_path] = []
            anns = self.annotations[image_path]
            
        for b in anns:
            if not isinstance(b, dict):
                continue
            # compare coordinates and label to detect duplicates
            if (
            abs(b["x"] - box["x"]) < 1
            and abs(b["y"] - box["y"]) < 1
            and abs(b["w"] - box["w"]) < 1
            and abs(b["h"] - box["h"]) < 1
            and b.get("label") == box.get("label")
        ):
                return False  # already exists
        anns.append(box)
        return True

    # -----------------------------
    # Finalize Box
    # -----------------------------
    def on_finalize_pencil_box(self, box: dict):
        """Finalize Pencil Tool annotation — save once only when right-click confirmed."""
        print("📝 AnnotatePage: on_finalize_pencil_box called")
        box["source"] = "pencil"
        self._finalize_generic_box(box)
        print("📝 AnnotatePage: on_finalize_pencil_box finished")

    def on_finalize_circle_box(self, box: dict):  # ✅ NEW
        """Finalize Circle Tool annotation."""
        box["source"] = "circle"
        self._finalize_generic_box(box)

    def _finalize_generic_box(self, box: dict):
        """Shared finalization logic."""
        print("📝 AnnotatePage: _finalize_generic_box called")
        box["label"] = getattr(self, "active_class", "unlabelled")
        box["color"] = getattr(self, "active_color", QColor("green")).name()

        # ✅ Add to in-memory annotations (only once)
        if self.current_image_path:
            if not self._safe_append_box(self.current_image_path, box):
                print("⚠️ Duplicate box skipped:", box)
                return

        # ✅ Draw it visually
        self.redraw_box(box)

        # ✅ Update Review Later
        self.add_review_thumbnail(self.current_image_path, box)
        if self.stacked.currentIndex() == 1:
            self.update_class_summary()

        # ✅ Save to disk (persistent store)
        self._persist_current_image()

        # ✅ Register undo/redo
        if self.current_image_path:
            self.add_box_undoable(self.current_image_path, box)

        print(f"✅ {box.get('source', 'Unknown')} Box finalized & saved once:", box)
        if self.active_tool == self.pencil_tool:
            self.pencil_tool.is_drawing = False
        elif self.active_tool == self.circle_tool:
            self.circle_tool.is_drawing = False

    def on_finalize_ai_box(self, box: dict):
        """Finalize AI Tool annotation — one-time save when right-click confirm."""
        box["source"] = "ai"
        box["label"] = getattr(self, "active_class", "unlabelled")
        box["color"] = getattr(self, "active_color", QColor("magenta")).name()

        if not self.current_image_path:
            print("❌ No current image path set, cannot save annotation!")
            return

        if not self._safe_append_box(self.current_image_path, box):
            print("⚠️ Duplicate box skipped:", box)
            return


    # ✅ Visualize and add to Review Later
        self.redraw_ai_box(box)
        self.add_review_thumbnail(self.current_image_path, box)
        if self.stacked.currentIndex() == 1:
            self.update_class_summary()

    # ✅ Persist + Undo record
        self._persist_current_image()
        self.add_box_undoable(self.current_image_path, box)

    # ✅ Clear candidates
        self.ai_tool.ai_candidates = []
        self.ai_tool.ai_candidate_index = 0

        print("🤖 AI Box finalized once:", box)

    # -----------------------------
    # Dataset & Image Handling
    # -----------------------------
    def load_images_from_dataset(self, images):
            self.image_list.clear()

            # ✅ Skip augmented & preview images
            clean_images = [
                p for p in images
                if all(x not in p for x in ["augmented", "previews"])
            ]

            for path in clean_images:
                item = QListWidgetItem(os.path.basename(path))
                item.setData(Qt.ItemDataRole.UserRole, path)
                self.image_list.addItem(item)

            total = len(clean_images)
            self.progress_label.setText(f"Progress: 0 / {total} (0%)")
            print(f"📂 Loaded {total} clean dataset images (no augmented/previews).")

            # Initialize progress tracker
            total = len(images)
            self.progress_label.setText(f"Progress: 0 / {total} (0%)")

    def update_image(self, index, image_path, total, highlight_box=None):
        self.current_image_path = image_path
        print(f"📷 Loaded image: {self.current_image_path}")
        if self.annotation_store:
            saved = self.annotation_store.get_image_annotations(image_path)
        if saved:
            self.annotations[image_path] = saved
        self.lbl_image_counter.setText(f"{index+1} / {total}")
        # ✅ Always reload from disk to avoid showing augmented images
        if os.path.exists(image_path):
            pixmap = QPixmap(image_path)
        else:
            print(f"⚠️ Missing image at {image_path}")
            return

        if not pixmap.isNull():

    # ✅ ensure image size recorded (width,height)
            if self.annotation_store:
                w, h = pixmap.width(), pixmap.height()
                if not self.annotation_store.get_image_size(image_path) or \
                    self.annotation_store.get_image_size(image_path) == [0, 0]:
                    self.annotation_store.set_image_annotations(image_path, 
                        self.annotations.get(image_path, []))
            self.scene.clear()

            self.scene.addPixmap(pixmap)
            self.ai_tool.load_image(pixmap.toImage(), image_path)
            anns = self.annotations.get(image_path, [])
            for ann in anns:
                # Defensive check: ensure ann is a dict
                if not isinstance(ann, dict):
                    continue
                    
                if ann.get("source") == "ai":
                    self.redraw_ai_box(ann)
                else:
                    self.redraw_box(ann)

            if highlight_box:
                self.flash_highlight_box(highlight_box)

            self.workspace.zoom_fit()
    # --- Auto-update progress tracking on image change ---
        from utils.annotation_store import save_progress
        try:
            total_images = self.image_list.count()
            completed = len([img for img in self.annotations.keys() if self.annotations[img]])
            save_progress(image_path, total_images, completed)
            pct = int((completed / max(total_images, 1)) * 100)
            self.progress_label.setText(f"Progress: {completed} / {total_images} ({pct}%)")
        except Exception as e:
            print(f"⚠️ Progress update failed: {e}")

    def load_image(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        self.update_image(self.image_list.currentRow(), path, self.image_list.count())

    from PyQt6.QtWidgets import QMessageBox

    def load_empty_conveyor_images(self):
        # Ask user
        choice = QMessageBox.question(
            self,
            "Load Empty Conveyor Images",
            "Do you want to upload a folder of images?\n"
            "Choose 'Yes' for Folder, 'No' for individual images.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        file_paths = []

        if choice == QMessageBox.StandardButton.Yes:
            # Upload folder
            folder = QFileDialog.getExistingDirectory(
                self, "Select Conveyor Image Folder"
            )
            if folder:
                for f in os.listdir(folder):
                    if f.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tiff")):
                        file_paths.append(os.path.join(folder, f))

        else:
            # Upload individual images
            files, _ = QFileDialog.getOpenFileNames(
                self,
                "Select Conveyor Images",
                "",
                "Images (*.png *.jpg *.jpeg *.bmp *.tiff)",
            )
            if files:
                file_paths.extend(files)

        # Normalize and store
        self.empty_conveyor_paths = [os.path.abspath(p) for p in file_paths]
        count = len(self.empty_conveyor_paths)
        print(f"📂 Loaded {count} empty conveyor images.")
        # ✅ Update ConveyorPage thumbnails
        main_win = self.window()
        if hasattr(main_win, "conveyor_page"):
            main_win.conveyor_page.conveyor_dataset.clear()
            main_win.conveyor_page.conveyor_dataset.add_images(
                self.empty_conveyor_paths
            )
            main_win.conveyor_page.load_thumbnails()

        # ✅ Popup confirmation
        if count > 0:
            QMessageBox.information(
                self,
                "Empty Conveyor Loaded",
                f"✅ {count} empty conveyor image(s) loaded successfully.",
            )
        else:
            QMessageBox.warning(
                self, "Empty Conveyor", "⚠️ No valid empty conveyor images were loaded."
            )

    def choose_empty_conveyor(self):
        from PyQt6.QtWidgets import QFileDialog

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Empty Conveyor Images",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        )
        if files:
            self.load_empty_conveyor_images(files)  # ✅ call here

    # -----------------------------
    # Class Handling
    # -----------------------------
    def add_class(self):
        # Ask for class name
        name, ok = QInputDialog.getText(self, "New Class", "Enter class name:")
        if not ok or not name.strip():
            return

        # Ask for color immediately
        color = QColorDialog.getColor()
        if not color.isValid():
            QMessageBox.warning(
                self, "Class Creation", "⚠️ Class must have a color. Try again."
            )
            return

        # Create class button
        btn = QPushButton(name)
        btn.setStyleSheet(f"background-color:{color.name()}; border:none; padding:5px;")

        # ✅ LEFT-CLICK → select this class
        btn.clicked.connect(lambda _, b=btn, c=color: self.set_active_class(b, c))

        # ✅ RIGHT-CLICK → context menu for edit/delete
        btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        btn.customContextMenuRequested.connect(
            lambda pos, b=btn: self.show_class_menu(b, pos)
        )

        # Add to UI + filter
        self.class_list.addWidget(btn)
        self.review_filter.addItem(name)

        # ✅ Set as active immediately
        self.active_class = name
        self.active_color = color
        self.ai_tool.set_active_class(name)
        print(f"🎨 New class added: {name}, Color: {color.name()}")

    def set_active_class(self, button, color=None):
        """Set this button's class as the active class for drawing."""
        self.active_class = button.text()
        if color:
            self.active_color = QColor(color)
        else:
            # extract color from stylesheet
            style = button.styleSheet()
            if "background-color" in style:
                try:
                    col_str = style.split("background-color:")[1].split(";")[0].strip()
                    self.active_color = QColor(col_str)
                except Exception:
                    self.active_color = QColor("green")  # fallback
        self.ai_tool.set_active_class(self.active_class)
        
        # ✅ Highlight the button instead of popup
        self.highlight_active_class_button(button)
        
        print(
            f"✏️ Active class switched → {self.active_class}, color {self.active_color.name()}"
        )

    def highlight_active_class_button(self, active_btn):
        """Visually highlight the active class button."""
        for i in range(self.class_list.count()):
            item = self.class_list.itemAt(i)
            if not item: continue
            btn = item.widget()
            if not btn: continue
            
            style = btn.styleSheet()
            if "background-color" in style:
                try:
                    col_str = style.split("background-color:")[1].split(";")[0].strip()
                except:
                    col_str = "green"
                
                base_style = f"background-color: {col_str}; padding: 5px;"
                
                if btn == active_btn:
                    # Active: White border + bold
                    btn.setStyleSheet(base_style + "border: 3px solid white; font-weight: bold;")
                else:
                    # Inactive: No border
                    btn.setStyleSheet(base_style + "border: none;")

    def show_class_menu(self, button, pos):
        menu = QMenu(self)
        edit_name_action = menu.addAction("Edit Name")
        edit_color_action = menu.addAction("Edit Color")
        delete_action = menu.addAction("Delete Class")

        action = menu.exec(button.mapToGlobal(pos))

        # --- Edit Class Name ---
        if action == edit_name_action:
            old_name = button.text()
            new_name, ok = QInputDialog.getText(
                self, "Edit Class Name", "Enter new name:", text=old_name
            )
            if ok and new_name.strip():
                button.setText(new_name)

                # 🔄 Update all annotations using this class
                for path, anns in self.annotations.items():
                    for box in anns:
                        if box["label"] == old_name:
                            box["label"] = new_name

                # 🔄 Refresh UI
                self.refresh_review_grid()
                if self.current_image_path:
                    self.update_image(
                        self.image_list.currentRow(),
                        self.current_image_path,
                        self.image_list.count(),
                    )
                self.update_class_summary()
                QMessageBox.information(
                    self, "Class Updated", f"✅ Renamed '{old_name}' → '{new_name}'"
                )

        # --- Edit Class Color ---
        elif action == edit_color_action:
            self.pick_color(button)

        # --- Delete Class ---
        elif action == delete_action:
            button.setParent(None)
            button.deleteLater()
            idx = self.review_filter.findText(button.text())
            if idx != 0:
                self.review_filter.removeItem(idx)

    def pick_color(self, button):
        color = QColorDialog.getColor()
        if color.isValid():
            button.setStyleSheet(
                f"background-color: {color.name()}; border:none; padding:5px;"
            )

            cls_name = button.text()

            # 🔄 Update all annotations with this class
            for path, anns in self.annotations.items():
                for box in anns:
                    if box["label"] == cls_name:
                        box["color"] = color.name()

            # 🔄 Refresh both review thumbnails and canvas
            self.refresh_review_grid()
            if self.current_image_path:
                self.update_image(
                    self.image_list.currentRow(),
                    self.current_image_path,
                    self.image_list.count(),
                )

            self.update_class_summary()

            # ✅ Set as active
            self.active_class = cls_name
            self.active_color = QColor(color.name())
            self.ai_tool.set_active_class(self.active_class)

            QMessageBox.information(
                self, "Class Updated", f"✅ Color updated for class '{cls_name}'"
            )

    def show_unlabelled_context_menu(self, pos, image_path, box, widget):
        menu = QMenu(self)

        # 1️⃣ Move to Class submenu
        move_menu = menu.addMenu("Move to Class")
        for i in range(self.class_list.count()):
            btn = self.class_list.itemAt(i).widget()
            if btn:
                action = move_menu.addAction(btn.text())
                action.triggered.connect(
                    lambda checked=False, cls_name=btn.text(), path=image_path, b=box: self.move_box_to_class(
                        path, b, cls_name
                    )
                )

        # 2️⃣ Delete option
        delete_action = menu.addAction("Delete")
        delete_action.triggered.connect(
            lambda: self.delete_unlabelled_box(image_path, box, widget)
        )

        lookup_action = menu.addAction("Look Up")
        lookup_action.triggered.connect(
            lambda _, path=image_path, b=box: self.lookup_unlabelled_image(path, b)
        )

        # Show menu
        menu.exec(widget.mapToGlobal(pos))

    def move_box_to_class(self, image_path, box, class_name):
        # assign label + color
        color = QColor("green")  # fallback
        for i in range(self.class_list.count()):
            btn = self.class_list.itemAt(i).widget()
            if btn and btn.text() == class_name:
                style = btn.styleSheet()
                if "background-color" in style:
                    try:
                        color = QColor(
                            style.split("background-color:")[1].split(";")[0].strip()
                        )
                    except Exception:
                        pass
                break

        box["label"] = class_name
        box["color"] = color.name()
        box["source"] = "manual"

        # add to annotations (Review Later)
        # add to annotations only if not already present
        anns = self.annotations.setdefault(image_path, [])
        if box not in anns:
            anns.append(box)

        # remove from unlabelled
        self.unlabelled_data = [
            (p, b)
            for (p, b) in self.unlabelled_data
            if not (p == image_path and b == box)
        ]

        # refresh UI
        self.rebuild_unlabelled_list()

        if self.stacked.currentIndex() == 1:  # if already in Review Later tab
            self.update_class_summary()
        self.update_class_summary()
        self._persist_current_image()
        if hasattr(self, "canvas") and self.canvas:
            self.canvas.update_annotation_label("unlabelled", class_name)

        QMessageBox.information(self, "Moved", f"✅ Box moved to class '{class_name}'.")

    def delete_unlabelled_box(self, image_path, box, widget):
        # 1. Remove from unlabelled_data
        self.unlabelled_data = [
            (p, b)
            for (p, b) in self.unlabelled_data
            if not (p == image_path and b == box)
        ]
        widget.setParent(None)
        self.rebuild_unlabelled_list()

        # 2. Remove from annotations (so canvas redraw won’t bring it back)
        if image_path in self.annotations:
            try:
                self.annotations[image_path].remove(box)
            except ValueError:
                pass  # box might not be in annotations if it was only unlabelled

        # 3. Refresh canvas immediately if this image is open
        if self.current_image_path == image_path:
            self.update_image(
                self.image_list.currentRow(), image_path, self.image_list.count()
            )
        self._persist_current_image()

        QMessageBox.information(self, "Deleted", "❌ Box deleted successfully.")

    def move_canvas_box_to_class(self, group, class_name):
        color = self.get_class_color(class_name)
        group.box_data["label"] = class_name
        group.box_data["color"] = color.name()
        group.box_data["source"] = "manual"

        if hasattr(group, "rect_item"):
            group.rect_item.setPen(QPen(color, 2))
        if hasattr(group, "poly_item") and group.poly_item:
            group.poly_item.setPen(QPen(color, 2))

        if hasattr(group, "label_items"):
            for item in group.label_items:
                if isinstance(item, QGraphicsRectItem):
                    item.setBrush(QColor(color.red(), color.green(), color.blue(), 180))

            if self.current_image_path:
                anns = self.annotations.setdefault(self.current_image_path, [])
                for ann in anns:
                    if ann is group.box_data:
                        ann.update(group.box_data)
                        break
                self.refresh_review_grid()
        self.update_class_summary()
        self._persist_current_image()

        QMessageBox.information(self, "Moved", f"✅ Box moved to class '{class_name}'.")

    def show_canvas_context_menu(self, event, group):
        menu = QMenu()

        # 1️⃣ Delete option
        confirm_action = menu.addAction("Confirm")
        confirm_action.triggered.connect(lambda _, g=group: self.confirm_box(g))
        delete_action = menu.addAction("Delete Selected")
        delete_action.triggered.connect(self.delete_selected_canvas_boxes)

        # 2️⃣ Confirm option

        # ✅ Show menu at cursor
        menu.exec(event.screenPos())

    def confirm_box(self, group):
        """Mark the bounding box as confirmed (finalized, no further edits)."""
        from PyQt6.QtWidgets import QGraphicsItem

        group.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        group.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
        print("✅ Box confirmed and finalized")

    def show_review_context_menu(self, pos):
        menu = QMenu(self)

        move_menu = menu.addMenu("Move to Class")
        for i in range(self.class_list.count()):
            btn = self.class_list.itemAt(i).widget()
            if btn:
                action = move_menu.addAction(btn.text())
                action.triggered.connect(
                    lambda _, cls=btn.text(): self.move_selected_review_boxes(cls)
                )

        delete_action = menu.addAction("Delete")
        delete_action.triggered.connect(self.delete_selected_review_boxes)

        menu.exec(self.review_list.viewport().mapToGlobal(pos))

    def move_review_box_to_class(self, image_path, box, class_name, widget):
        color = self.get_class_color(class_name)
        box["label"] = class_name
        box["color"] = color.name()
        box["source"] = "manual"

        anns = self.annotations.get(image_path, [])
        for ann in anns:
            if ann is box:
                ann.update(box)
                break

        # Refresh grid + scene
        self.refresh_review_grid()
        if self.current_image_path == image_path:
            self.update_image(
                self.image_list.currentRow(), image_path, self.image_list.count()
            )

        self.update_class_summary()
        self._persist_current_image()

        QMessageBox.information(self, "Moved", f"✅ Box moved to class '{class_name}'.")

    def delete_review_box(self, image_path, box, widget=None):
        if image_path in self.annotations:
            try:
                self.annotations[image_path].remove(box)

            except ValueError:
                pass

        for i in range(self.review_list.count()):
            item = self.review_list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == (image_path, box):
                self.review_list.takeItem(i)
                break
        if self.current_image_path == image_path:
            self.update_image(
                self.image_list.currentRow(), image_path, self.image_list.count()
            )

        self.refresh_review_grid()

        if self.current_image_path == image_path:
            self.update_image(
                self.image_list.currentRow(), image_path, self.image_list.count()
            )
        self._persist_current_image()

        self.update_class_summary()

        QMessageBox.information(self, "Deleted", "🗑️ Box deleted successfully")

    def lookup_unlabelled_image(self, image_path, box):
        if not image_path:
            return

        # Switch to All tab
        self.switch_tab(0)

        # Find index in image_list
        index = None
        for i in range(self.image_list.count()):
            if self.image_list.item(i).data(Qt.ItemDataRole.UserRole) == image_path:
                index = i
                break

        if index is not None:
            self.image_list.setCurrentRow(index)
            # ✅ Pass box to highlight it after drawing
            self.update_image(
                index, image_path, self.image_list.count(), highlight_box=box
            )

    def flash_highlight_box(self, box):

        from PyQt6.QtCore import QTimer

        poly = None
        if box.get("polygon"):
            poly = QPolygonF([QPointF(px, py) for px, py in box["polygon"]])

        if poly:
            item = self.scene.addPolygon(poly, QPen(QColor("yellow"), 4))
        else:
            item = self.scene.addRect(
                box["x"], box["y"], box["w"], box["h"], QPen(QColor("yellow"), 4)
            )

        # Flash effect → remove after 1.5 sec
        QTimer.singleShot(1500, lambda: self.scene.removeItem(item))

    def run_autodetect_all(self):
        if self.bg_lab_min is None or self.bg_lab_max is None:
            QMessageBox.warning(self, "Auto Detect", "⚠️ Build background model first!")
            return
            # ⚠️ Check if autodetect already has results
        if (
            self.unlabelled_data
        ):  # ✅ unlabelled_data already stores all autodetect results

            msg = QMessageBox(self)
            msg.setWindowTitle("Auto Detect")
            msg.setText(
                "Auto-detected annotations already exist.\nWhat would you like to do?"
            )
            replace_btn = msg.addButton(
                "🔄 Replace Existing Detections", QMessageBox.ButtonRole.AcceptRole
            )
            append_btn = msg.addButton(
                "➕ Append New Detections", QMessageBox.ButtonRole.ActionRole
            )
            cancel_btn = msg.addButton("❌ Cancel", QMessageBox.ButtonRole.RejectRole)
            msg.exec()

            clicked = msg.clickedButton()
            if clicked == cancel_btn:
                return
            elif clicked == replace_btn:
                # remove all existing autodetect boxes everywhere
                for path in list(self.annotations.keys()):
                    self.annotations[path] = [
                        b
                        for b in self.annotations[path]
                        if b.get("source") != "autodetect"
                    ]
                self.unlabelled_data = []
                self.rebuild_unlabelled_list()

                if self.current_image_path:
                    self.update_image(
                        self.image_list.currentRow(),
                        self.current_image_path,
                        self.image_list.count(),
                    )
                self._persist_current_image()
                QMessageBox.information(
                    self, "Auto Detect", "✅ Existing autodetect results cleared."
                )
        # if append_btn → just continue, keep old ones

        # gather all dataset images
        image_paths = []
        for i in range(self.image_list.count()):
            path = self.image_list.item(i).data(Qt.ItemDataRole.UserRole)
            if path:
                image_paths.append(path)

        if not image_paths:
            QMessageBox.warning(self, "Auto Detect", "⚠️ No images loaded.")
            return

        # get params
        min_area = self.spin_min_area.value()
        kernel_w = self.spin_kernel_w.value()
        kernel_h = self.spin_kernel_h.value()

        def progress_cb(i, n, path):
            percent = int(i * 100 / n)
            self.progress.setValue(percent)
            QApplication.processEvents()  # ✅ force UI to refresh immediately

        results = run_autodetect_on_images(
            image_paths,
            self.bg_lab_min,
            self.bg_lab_max,
            min_area=min_area,
            morph_kernel=(kernel_w, kernel_h),
            progress_cb=progress_cb,
        )

        added = 0
        for path, boxes in results.items():
            for b in boxes:
                box = {
                    "x": b["x"],
                    "y": b["y"],
                    "w": b["width"],
                    "h": b["height"],
                    "polygon": b["polygon"],
                    "label": "unlabelled",
                    "color": "#AAAAAA",
                    "source": "autodetect",
                }
                # ✅ ONLY unlabelled_data

                # still save in annotations
                self.unlabelled_data.append((path, box))
                self.annotations.setdefault(path, []).append(box)
                if self.current_image_path == path:
                    self.redraw_box(box)

        self.progress.setValue(100)
        print(f"✅ Auto-detect finished. Added {added} objects.")

        # jump user to Unlabelled tab
        self.switch_tab(2)
        self.rebuild_unlabelled_list()
        self._persist_current_image()
        QMessageBox.information(
            self,
            "Auto Detect",
            f"✅ Detection complete: {len(self.unlabelled_data)} objects.",
        )

    def move_selected_review_boxes(self, class_name):
        selected = self.review_list.selectedItems()
        for item in selected:
            image_path, box = item.data(Qt.ItemDataRole.UserRole)
            color = self.get_class_color(class_name)
            box["label"] = class_name
            box["color"] = color.name()
            box["source"] = "manual"
        self.refresh_review_grid()
        self.update_class_summary()
        self._persist_current_image()

        QMessageBox.information(
            self, "Moved", f"✅ {len(selected)} boxes moved to '{class_name}'."
        )

    def delete_selected_review_boxes(self):
        items = self.review_list.selectedItems()
        if not items:
            return
        boxes = []
        img_path = None
        for it in items:
            p, b = it.data(Qt.ItemDataRole.UserRole)
            img_path = p
            boxes.append(b)

        # NEW: single undo step for bulk delete
        self.bulk_delete_undoable(img_path, boxes)
        selected = self.review_list.selectedItems()
        for item in selected:
            image_path, box = item.data(Qt.ItemDataRole.UserRole)
            if image_path in self.annotations and box in self.annotations[image_path]:
                self.annotations[image_path].remove(box)
            self.review_list.takeItem(self.review_list.row(item))
        if selected:
            image_path, _ = selected[0].data(Qt.ItemDataRole.UserRole)
            if self.current_image_path == image_path:
                self.update_image(
                    self.image_list.currentRow(), image_path, self.image_list.count()
                )
        self.update_class_summary()
        self._persist_current_image()

        QMessageBox.information(self, "Deleted", f"🗑️ Deleted {len(selected)} boxes.")

    def move_selected_canvas_boxes(self, class_name):
        color = self.get_class_color(class_name)
        selected = self.scene.selectedItems()
        for item in selected:
            if hasattr(item, "box_data"):
                item.box_data["label"] = class_name
                item.box_data["color"] = color.name()
                if hasattr(item, "rect_item"):
                    item.rect_item.setPen(QPen(color, 2))
                if hasattr(item, "poly_item") and item.poly_item:
                    item.poly_item.setPen(QPen(color, 2))
        self.refresh_review_grid()
        self.update_class_summary()
        self._persist_current_image()

        QMessageBox.information(
            self, "Moved", f"✅ {len(selected)} boxes moved to '{class_name}'."
        )

    def filter_review_list(self, selected_class):
        self.review_list.clear()

        for image_path, boxes in self.annotations.items():
            for box in boxes:
                # Defensive check: ensure box is a dict
                if not isinstance(box, dict):
                    continue
                    
                if selected_class == "All Classes" or box.get("label") == selected_class:
                    self.add_review_thumbnail(image_path, box)

    def refresh_review_filter(self):
        current = self.review_filter.currentText()
        self.review_filter.clear()
        self.review_filter.addItem("All Classes")

        for i in range(self.class_list.count()):
            btn = self.class_list.itemAt(i).widget()
            if btn:
                self.review_filter.addItem(btn.text())

        # try to restore previous selection
        idx = self.review_filter.findText(current)
        if idx >= 0:
            self.review_filter.setCurrentIndex(idx)

    def delete_canvas_box(self, group):
        """Delete a single annotation box immediately and refresh scene."""
        box = getattr(group, "box_data", None)
        if box and self.current_image_path:
            self.delete_box_undoable(self.current_image_path, box)
            return
        if self.current_image_path in self.annotations:
            try:
                self.annotations[self.current_image_path].remove(group.box_data)
            except ValueError:
                pass

        # ✅ Rebuild the scene for this image
        self.update_image(
            self.image_list.currentRow(),
            self.current_image_path,
            self.image_list.count(),
        )

        if self.stacked.currentIndex() == 1:  # Review Later tab
            self.refresh_review_grid()
            self.update_class_summary()
        self._persist_current_image()
        QMessageBox.information(self, "Deleted", "🗑️ Box deleted immediately.")

    def delete_selected_canvas_boxes(self):
        """Delete multiple selected annotation boxes and refresh scene."""
        if self.current_image_path:
            boxes = [
                it.box_data
                for it in self.scene.selectedItems()
                if hasattr(it, "box_data")
            ]
            if boxes:
                self.bulk_delete_undoable(self.current_image_path, boxes)
                return
        selected = self.scene.selectedItems()
        count = 0
        if self.current_image_path in self.annotations:
            for item in selected:
                if hasattr(item, "box_data"):
                    try:
                        self.annotations[self.current_image_path].remove(item.box_data)
                        count += 1
                    except ValueError:
                        pass

        # ✅ Rebuild the scene for this image
        self.update_image(
            self.image_list.currentRow(),
            self.current_image_path,
            self.image_list.count(),
        )

        if self.stacked.currentIndex() == 1:  # Review Later tab
            self.refresh_review_grid()
            self.update_class_summary()
        self._persist_current_image()
        QMessageBox.information(self, "Deleted", f"🗑️ Deleted {count} boxes.")
    # -----------------------------
# Resume Annotation Function
# -----------------------------
    def resume_last_annotation(self):
        """Jump to the last annotated image from previous session."""
        data = load_progress()
        if not data:
            QMessageBox.information(self, "No Progress Found",
                                "No previous annotation session found.")
            return

        last_img = data.get("last_image")
        if not last_img or last_img not in [self.image_list.item(i).data(Qt.ItemDataRole.UserRole)
                                        for i in range(self.image_list.count())]:
            QMessageBox.warning(self, "Image Missing",
                            "The last annotated image is not in your dataset.")
            return

    # find index and load
        for i in range(self.image_list.count()):
            if self.image_list.item(i).data(Qt.ItemDataRole.UserRole) == last_img:
                self.image_list.setCurrentRow(i)
                self.load_image(self.image_list.item(i))
                QMessageBox.information(
                    self,
                    "Session Resumed",
                    f"✅ Resumed from image:\n{os.path.basename(last_img)}"
            )
                break
