import cv2
import numpy as np
from PyQt6.QtCore import QPointF, Qt, QRectF
from PyQt6.QtGui import QPolygonF, QPen, QBrush, QColor


class AIToolBackend:
    def __init__(self, scene=None, class_colors_getter=None):
        """
        Backend for AI Tool
        :param scene: QGraphicsScene (optional, can be set later)
        :param class_colors_getter: function(class_name) -> QColor
        """
        self.scene = scene
        self.class_colors_getter = class_colors_getter or (lambda cls: QColor("red"))
        self.qimg = None
        self.image_path = None

        self.ai_candidates = []
        self.ai_candidate_index = 0
        self.active_class = None

        self.confirmed = []  # store locked polygons

    def set_active_class(self, class_name: str):
        """Update which class is currently active (for correct coloring)."""
        self.active_class = class_name

    def load_image(self, qimg, path):
        """Load image to backend."""
        self.qimg = qimg
        self.image_path = path
        self.ai_candidates = []
        self.ai_candidate_index = 0
        self.confirmed.clear()

    def process_ai_click(self, click_pos):
        """Detect particle around clicked point and generate candidates."""
        if self.qimg is None:
            return False

        # Convert to OpenCV BGR
        image = self.qimg.copy()
        ptr = image.bits()
        ptr.setsize(image.sizeInBytes())
        arr = np.array(ptr).reshape(image.height(), image.width(), 4)
        bgr = arr[:, :, :3]
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

        # Step 1: Find dominant background hue using histogram
        hue_hist = cv2.calcHist([hsv], [0], None, [180], [0, 180])
        dominant_hue = int(np.argmax(hue_hist))

        # Step 2: Build background mask (remove bg color range)
        bg_lower = np.array([max(0, dominant_hue - 10), 30, 30])
        bg_upper = np.array([min(179, dominant_hue + 10), 255, 255])
        bg_mask = cv2.inRange(hsv, bg_lower, bg_upper)

        # Step 3: Invert mask → keep only non-background
        mask = cv2.bitwise_not(bg_mask)

        # Step 4: Find contours (raw, with shadows)
        contours_shadow, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Step 5: Remove shadows (without shadows version)
        shadow_mask = cv2.inRange(hsv, (0, 0, 0), (179, 255, 60))  # dark = shadows
        mask_noshadow = cv2.bitwise_and(mask, cv2.bitwise_not(shadow_mask))
        contours_noshadow, _ = cv2.findContours(mask_noshadow, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        found_shadow = None
        found_noshadow = None

        # --- find contour in shadow version ---
        for cnt in contours_shadow:
            if cv2.pointPolygonTest(cnt, (click_pos.x(), click_pos.y()), False) >= 0:
                found_shadow = cnt
                break

        # --- find contour in no-shadow version ---
        for cnt in contours_noshadow:
            if cv2.pointPolygonTest(cnt, (click_pos.x(), click_pos.y()), False) >= 0:
                found_noshadow = cnt
                break

        # --- nothing found ---
        if found_shadow is None and found_noshadow is None:
            return False

        # Reset candidates
        self.ai_candidates = []

        # First = with shadow, Second = without shadow
        if found_shadow is not None:
            self._generate_candidates(found_shadow, variations=False)  # only base polygon
        if found_noshadow is not None:
            self._generate_candidates(found_noshadow, variations=False)  # only base polygon

        # After both, add variations for whichever contour we have
        base_contour = found_noshadow if found_noshadow is not None else found_shadow
        if base_contour is not None:
            self._generate_candidates(base_contour, variations=True)

        self.ai_candidate_index = 0
        return True

    def _generate_candidates(self, contour, variations=True):
        """Generate approximations. If variations=False, only add exact contour."""
        if not variations:
            pts = [QPointF(pt[0][0], pt[0][1]) for pt in contour]
            self.ai_candidates.append(pts)
            return

        # add multiple simplified polygons
        for eps in [0.002, 0.004, 0.006, 0.008, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05]:
            approx = cv2.approxPolyDP(contour, eps * cv2.arcLength(contour, True), True)
            pts = [QPointF(pt[0][0], pt[0][1]) for pt in approx]
            self.ai_candidates.append(pts)

    def cycle_candidate(self):
        """Cycle through candidates when left clicking again (keeps looping)."""
        if not self.ai_candidates:
            return None

        self.ai_candidate_index += 1
        if self.ai_candidate_index >= len(self.ai_candidates):
            # reset with new randomization to keep cycling forever
            contour = np.array([[[p.x(), p.y()]] for p in self.ai_candidates[-1]], dtype=np.int32)
            self.ai_candidates = []
            self._generate_candidates(contour, variations=True)
            self.ai_candidate_index = 0

        return self.ai_candidates[self.ai_candidate_index]

    def show_current_ai_candidate(self):
        """Draw candidate polygon as preview."""
        if not self.ai_candidates or self.scene is None:
            return

        # remove old preview
        for item in self.scene.items():
            if item.data(0) == "ai_preview":
                self.scene.removeItem(item)

        points = self.ai_candidates[self.ai_candidate_index]
        poly = QPolygonF(points)
        color = self.class_colors_getter(self.active_class or "default")

        # outline + shaded preview
        ai_item = self.scene.addPolygon(
            poly,
            QPen(color, 2),
            QBrush(color, Qt.BrushStyle.Dense4Pattern)
        )
        ai_item.setData(0, "ai_preview")

    def confirm_annotation(self):
        """Confirm current candidate as final annotation."""
        if not self.ai_candidates:
            return None
        return self.ai_candidates[self.ai_candidate_index]

    def lock_current_candidate(self):
        """Lock the current candidate permanently (polygon outline + green bbox)."""
        if not self.ai_candidates or self.scene is None:
            return

        # remove old preview shading
        self.clear_preview()

        points = self.ai_candidates[self.ai_candidate_index]
        poly = QPolygonF(points)
        color = self.class_colors_getter(self.active_class or "default")

        # polygon outline only
        self.scene.addPolygon(poly, QPen(color, 2), QBrush(Qt.BrushStyle.NoBrush))

        # bounding box in green
        xs = [p.x() for p in points]
        ys = [p.y() for p in points]
        rect = QRectF(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
        self.scene.addRect(rect, QPen(QColor("green"), 4))

        # store & clear
      # ✅ just store, don’t clear yet
        self.confirmed.append(points)
# (do NOT clear ai_candidates here)


    def clear_preview(self):
        """Remove any temporary AI preview polygons."""
        if self.scene:
            for item in self.scene.items():
                if item.data(0) == "ai_preview":
                    self.scene.removeItem(item)

    def deactivate(self):
        """Deactivate tool and clear previews."""
        self.clear_preview()
        self.ai_candidates = []
        self.ai_candidate_index = 0
