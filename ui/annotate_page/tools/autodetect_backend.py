# autodetect_backend.py
"""
Pure backend for Auto-Detect (pixel-accurate, no JSON saving):
- Builds a LAB background color range model from a folder of empty-conveyor images
- Detects all foreground "particles" in images using that model
- Returns bounding boxes and exact boundary polygons
- Optionally saves cropped thumbnails into an output folder

Dependencies: opencv-python, numpy
"""

from __future__ import annotations
import os
import cv2
from typing import List, Tuple, Dict, Callable, Optional
import numpy as np


# -------------------------------
# Background model (LAB range)
# -------------------------------

def build_background_lab_range(bg_image_paths: List[str]) -> Tuple[np.ndarray, np.ndarray]:
    """
    Load a list of 'empty conveyor' images and compute LAB min/max across all pixels.
    Returns:
        (lab_min, lab_max) as uint8 arrays of shape (3,)
    """
    lab_pixels = []
    for p in bg_image_paths:
        img = cv2.imread(p)
        if img is None:
            continue
        img_lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        lab_pixels.append(img_lab.reshape(-1, 3).astype(np.float32))

    if not lab_pixels:
        raise ValueError("No valid background images were loaded.")

    all_pixels = np.vstack(lab_pixels)
    lab_min = np.min(all_pixels, axis=0).astype(np.uint8)
    lab_max = np.max(all_pixels, axis=0).astype(np.uint8)
    return lab_min, lab_max


# -------------------------------
# Foreground mask
# -------------------------------

def compute_foreground_mask_range(img_bgr: np.ndarray,
                                  bg_lab_min: np.ndarray,
                                  bg_lab_max: np.ndarray) -> np.ndarray:
    """
    Convert BGR image to LAB and produce a foreground mask by inverting the background inRange.
    """
    img_lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    bg_mask = cv2.inRange(img_lab, bg_lab_min, bg_lab_max)  # background
    fg_mask = cv2.bitwise_not(bg_mask)                      # foreground
    return fg_mask


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    """Fill internal holes so particles are solid and not split."""
    contours, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(mask)
    for cnt in contours:
        cv2.drawContours(filled, [cnt], 0, 255, -1)
    return filled


# -------------------------------
# Detection on a single image
# -------------------------------

def detect_particles_in_image(
    image_path: str,
    bg_lab_min: np.ndarray,
    bg_lab_max: np.ndarray,
    *,
    min_area: int = 500,
    morph_kernel: Tuple[int, int] = (5, 5),
    save_crops_dir: Optional[str] = None,
    crop_prefix: Optional[str] = None
) -> List[Dict]:
    """
    Detect foreground particles in a single image using LAB background model.

    Returns:
        List of dicts:
        {
          "label": "unlabelled",
          "x": int, "y": int, "width": int, "height": int,
          "polygon": List[(x,y)]
        }
    """
    img = cv2.imread(image_path, cv2.IMREAD_COLOR)
    if img is None:
        return []

    # 1) Foreground mask
    mask = compute_foreground_mask_range(img, bg_lab_min, bg_lab_max)

    # 2) Morphology → light closing to connect cracks
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, morph_kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)

    # 3) Fill holes
    mask = _fill_holes(mask)

    # 4) Contours (pixel-accurate, external only)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

    boxes = []
    base = os.path.splitext(os.path.basename(image_path))[0]

    if save_crops_dir:
        os.makedirs(save_crops_dir, exist_ok=True)

    idx = 0
    for cnt in contours:
        if cv2.contourArea(cnt) < min_area:
            continue

        x, y, bw, bh = cv2.boundingRect(cnt)
        polygon = [(int(pt[0][0]), int(pt[0][1])) for pt in cnt]  # full boundary

        box = {
            "label": "unlabelled",
            "x": int(x),
            "y": int(y),
            "width": int(bw),
            "height": int(bh),
            "polygon": polygon
        }
        boxes.append(box)

        # Optional crop save
        if save_crops_dir:
            crop = img[y:y+bh, x:x+bw].copy()
            vis = crop.copy()
            local_poly = np.array([[(px - x, py - y)] for (px, py) in polygon], dtype=np.int32)
            cv2.polylines(vis, [local_poly], isClosed=True, thickness=1, color=(0, 255, 0))
            cv2.rectangle(vis, (0, 0), (bw-1, bh-1), (0, 255, 0), 1)
            vis = _downscale_max(vis, max_side=1000)

            prefix = crop_prefix if crop_prefix else base
            out_path = os.path.join(save_crops_dir, f"{prefix}_{idx}.png")
            cv2.imwrite(out_path, vis)
            idx += 1

    return boxes


def _downscale_max(img: np.ndarray, max_side: int = 1000) -> np.ndarray:
    h, w = img.shape[:2]
    scale = min(max_side / max(h, w), 1.0)
    if scale < 1.0:
        new_w = int(w * scale)
        new_h = int(h * scale)
        return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return img


# -------------------------------
# Batch run
# -------------------------------

def run_autodetect_on_images(
    image_paths: List[str],
    bg_lab_min: np.ndarray,
    bg_lab_max: np.ndarray,
    *,
    min_area: int = 500,
    morph_kernel: Tuple[int, int] = (5, 5),
    save_crops_dir: Optional[str] = None,
    progress_cb: Optional[Callable[[int, int, str], None]] = None
) -> Dict[str, List[Dict]]:
    results: Dict[str, List[Dict]] = {}

    if save_crops_dir:
        os.makedirs(save_crops_dir, exist_ok=True)

    for i, path in enumerate(image_paths, 1):
        if progress_cb:
            progress_cb(i, len(image_paths), path)

        boxes = detect_particles_in_image(
            path,
            bg_lab_min,
            bg_lab_max,
            min_area=min_area,
            morph_kernel=morph_kernel,
            save_crops_dir=save_crops_dir,
            crop_prefix=os.path.splitext(os.path.basename(path))[0]
        )
        results[path] = boxes

    return results


# -------------------------------
# CLI usage
# -------------------------------

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Auto-Detect backend runner (pixel-accurate, no JSON)")
    parser.add_argument("--bg_dir", required=True, help="Folder with empty conveyor images")
    parser.add_argument("--img_dir", required=True, help="Folder with images to detect")
    parser.add_argument("--out_dir", help="Optional folder to save crops (unlabelled/)")
    parser.add_argument("--min_area", type=int, default=500)
    parser.add_argument("--morph_kernel", type=int, nargs=2, default=(5, 5), metavar=("W", "H"))
    args = parser.parse_args()

    # 1) Build background model
    bg_paths = [os.path.join(args.bg_dir, f) for f in os.listdir(args.bg_dir)
                if f.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"))]
    lab_min, lab_max = build_background_lab_range(bg_paths)

    # 2) Collect images
    img_paths = [os.path.join(args.img_dir, f) for f in os.listdir(args.img_dir)
                 if f.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"))]

    # 3) Run
    def progress(i, n, path):
        print(f"[{i}/{n}] {os.path.basename(path)}")

    crops_dir = os.path.join(args.out_dir, "unlabelled") if args.out_dir else None
    ann = run_autodetect_on_images(
        img_paths,
        lab_min, lab_max,
        min_area=args.min_area,
        morph_kernel=tuple(args.morph_kernel),
        save_crops_dir=crops_dir,
        progress_cb=progress
    )

    # 4) Print summary
    total = sum(len(v) for v in ann.values())
    print(f"Detected {total} objects in {len(img_paths)} images.")
    if crops_dir:
        print(f"Crops saved under: {crops_dir}")
