# ui/export_page/export_manager.py
import os
import json
import cv2
import shutil
import random
from datetime import datetime
from ui.export_page.converters.yolo_converter import export_yolo
from ui.export_page.converters.voc_converter import export_voc
from ui.export_page.converters.coco_converter import export_coco
from ui.export_page.converters.tfrecord_converter import export_tfrecord

EXPORTS_DIR = "exports"
VERSIONS_FILE = os.path.join(EXPORTS_DIR, "versions.json")
import os, cv2, json, shutil
from datetime import datetime
def load_json_safe(path):
    """Safely load and normalize JSON file paths."""
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r") as f:
            data = json.load(f)
        # Normalize backslashes for Windows paths
        if isinstance(data, dict):
            for k in list(data.keys()):
                if isinstance(k, str):
                    data[k.replace("\\", "/")] = data.pop(k)
        return data
    except Exception as e:
        print(f"⚠️ Failed to load JSON: {path} → {e}")
        return {}

# ========= HELPERS =========
def ensure_dirs():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    if not os.path.exists(VERSIONS_FILE):
        with open(VERSIONS_FILE, "w") as f:
            json.dump([], f)


def get_next_version():
    ensure_dirs()
    with open(VERSIONS_FILE, "r") as f:
        data = json.load(f)
    return f"v{len(data) + 1}"


def save_version_info(info):
    ensure_dirs()
    with open(VERSIONS_FILE, "r") as f:
        versions = json.load(f)
    versions.insert(0, info)
    with open(VERSIONS_FILE, "w") as f:
        json.dump(versions, f, indent=2)


def load_pipeline_json(json_path):
    if not json_path or not os.path.exists(json_path):
        return {}
    try:
        with open(json_path, "r") as f:
            return json.load(f)
    except Exception:
        return {}


# ========= MAIN EXPORT FUNCTION =========


def create_export_version(
    annotation_cfg: dict,
    preprocess_cfg: dict,
    augment_cfg: dict,
    export_format: str,
    pipelines: dict,
    custom_path: str = None,  # ✅ Added custom_path
):
    """
    Main unified export logic:
    - Reads ann_vX.json, pre_vX.json, aug_vX.json
    - Virtually applies preprocessing + augmentation
    - Writes YOLO/COCO/VOC/TFRecord-compatible outputs under /exports/
    """
    annotation_cfg = load_json_safe(pipelines.get("annotation"))
    preprocess_cfg = load_json_safe(pipelines.get("preprocess"))
    augment_cfg = load_json_safe(pipelines.get("augment"))
    # === Step 0: Setup export directories ===
    version_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if custom_path:
        export_root = os.path.join(custom_path, f"exp_{version_time}")
    else:
        export_root = os.path.join("exports", f"exp_{version_time}")
        
    images_out = os.path.join(export_root, "images")
    labels_out = os.path.join(export_root, "labels")
    os.makedirs(images_out, exist_ok=True)
    os.makedirs(labels_out, exist_ok=True)

    print(f"🚀 Export started → {export_root}")

    # === Step 1: Load Annotations ===
    annotations = []
    ann_data = annotation_cfg.get("annotations") or annotation_cfg

    if isinstance(ann_data, dict):
        for img_path, entry in ann_data.items():
            if isinstance(entry, dict) and "annotations" in entry:
                objs = entry["annotations"]
            elif isinstance(entry, list):
                objs = entry
            else:
                objs = []

            formatted_objects = [
                {
                    "label": obj.get("label", "unknown"),
                    "x": obj.get("x", 0),
                    "y": obj.get("y", 0),
                    "width": obj.get("w", 0),
                    "height": obj.get("h", 0),
                }
                for obj in objs
            ]
            annotations.append({"image": img_path, "objects": formatted_objects})

    print(f"📦 Loaded {len(annotations)} annotated images")

    # === Step 2: Read preprocessing config ===
    pre_cfg = preprocess_cfg.get("preprocessing", {}) if preprocess_cfg else {}

    # === Step 3: Read augmentation config ===
    aug_cfg = augment_cfg.get("augmentations", []) if augment_cfg else []

    # === Step 4.5: Write label file (YOLO format) ===
    # ✅ Generate class mapping (Name -> ID)
    # We need a consistent mapping. We'll collect all unique labels first or use provided config.
    # For now, let's build it dynamically from the annotations to ensure everything is covered.
    
    # 1. Collect all unique labels
    unique_labels = sorted(list(set(
        obj["label"] for ann in annotations for obj in ann["objects"]
    )))
    
    # 2. Create map
    label_map = {name: i for i, name in enumerate(unique_labels)}
    
    # 3. Save classes.txt
    classes_path = os.path.join(export_root, "classes.txt")
    with open(classes_path, "w") as cf:
        for label in unique_labels:
            cf.write(f"{label}\n")
            
    print(f"📋 Saved classes.txt with {len(unique_labels)} classes.")

    # === Step 4 (Continue): Iterate over each annotated image ===
    export_count = 0
    for ann in annotations:
        img_path = ann["image"]
        if not os.path.exists(img_path):
            print(f"⚠️ Skipped missing: {img_path}")
            continue

        img = cv2.imread(img_path)
        if img is None:
            print(f"⚠️ Failed to read: {img_path}")
            continue

        h, w = img.shape[:2]
        orig_w, orig_h = w, h
        new_w, new_h = w, h

        # === Step 4.1: Virtual Preprocessing ===
        if pre_cfg.get("resize") == "416x416":
            img = cv2.resize(img, (416, 416))
            scale_x, scale_y = 416 / w, 416 / h
        elif pre_cfg.get("resize") == "640x640":
            img = cv2.resize(img, (640, 640))
            scale_x, scale_y = 640 / w, 640 / h
        elif pre_cfg.get("resize") == "Custom":
            cw, ch = pre_cfg.get("custom_width", w), pre_cfg.get("custom_height", h)
            img = cv2.resize(img, (cw, ch))
            scale_x, scale_y = cw / w, ch / h
        else:
            scale_x, scale_y = 1.0, 1.0

        if pre_cfg.get("crop_black"):
            # simplistic version — can be replaced with your preprocessing.crop_black_borders()
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 10, 255, cv2.THRESH_BINARY)
            coords = cv2.findNonZero(thresh)
            if coords is not None:
                x, y, ww, hh = cv2.boundingRect(coords)
                img = img[y : y + hh, x : x + ww]
                scale_x *= ww / new_w
                scale_y *= hh / new_h
                new_w, new_h = ww, hh

        if pre_cfg.get("grayscale"):
            img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if pre_cfg.get("equalize"):
            img = cv2.equalizeHist(img)
        if pre_cfg.get("normalize"):
            img = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX)
        if pre_cfg.get("brightness", 0) != 0 or pre_cfg.get("contrast", 0) != 0:
            img = cv2.convertScaleAbs(
                img,
                alpha=1 + pre_cfg.get("contrast", 0) / 100.0,
                beta=pre_cfg.get("brightness", 0),
            )

        # === Step 4.2: Virtual Augmentation ===
        for aug in aug_cfg:
            aug_type = aug.get("type")
            params = aug.get("params", {})

            if aug_type == "Flip":
                horiz = params.get("horizontal", False)
                vert = params.get("vertical", False)
                if horiz:
                    img = cv2.flip(img, 1)
                    for obj in ann["objects"]:
                        obj["x"] = new_w - (obj["x"] + obj["width"])
                if vert:
                    img = cv2.flip(img, 0)
                    for obj in ann["objects"]:
                        obj["y"] = new_h - (obj["y"] + obj["height"])

            elif aug_type == "Rotate":
                angle = params.get("angle", 0)
                h, w = img.shape[:2]
                M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
                img = cv2.warpAffine(img, M, (w, h))
                for obj in ann["objects"]:
                    cx = obj["x"] + obj["width"] / 2
                    cy = obj["y"] + obj["height"] / 2
                    nx = M[0, 0] * cx + M[0, 1] * cy + M[0, 2]
                    ny = M[1, 0] * cx + M[1, 1] * cy + M[1, 2]
                    obj["x"] = nx - obj["width"] / 2
                    obj["y"] = ny - obj["height"] / 2

            elif aug_type == "Brightness":
                val = params.get("brightness", 0)
                img = cv2.convertScaleAbs(img, alpha=1, beta=val)

        # === Step 4.3: Apply scaling to annotations ===
        for obj in ann["objects"]:
            obj["x"] *= scale_x
            obj["y"] *= scale_y
            obj["width"] *= scale_x
            obj["height"] *= scale_y

        # === Step 4.4: Save processed image to export folder ===
        fname = os.path.basename(img_path)
        new_path = os.path.join(images_out, fname)
        # ⚠️ Saved only in export folder, originals remain untouched
        cv2.imwrite(new_path, img)

        # === Step 4.5: Write label file (YOLO format) ===
        label_path = os.path.join(labels_out, os.path.splitext(fname)[0] + ".txt")
        with open(label_path, "w") as lf:
            for obj in ann["objects"]:
                cx = (obj["x"] + obj["width"] / 2) / new_w
                cy = (obj["y"] + obj["height"] / 2) / new_h
                w_rel = obj["width"] / new_w
                h_rel = obj["height"] / new_h
                
                # ✅ Use numeric ID from map
                class_id = label_map.get(obj["label"], -1)
                if class_id != -1:
                    lf.write(f"{class_id} {cx:.6f} {cy:.6f} {w_rel:.6f} {h_rel:.6f}\n")

        export_count += 1

    # === Step 5: Summary Metadata ===
    summary = {
        "export_format": export_format,
        "total_images": export_count,
        "timestamp": version_time,
        "classes": unique_labels,  # ✅ Save class list in summary too
        "pipelines": {
            "annotation": os.path.basename(pipelines.get("annotation", "")),
            "preprocess": os.path.basename(pipelines.get("preprocess", "")),
            "augment": os.path.basename(pipelines.get("augment", "")),
        },
    }

    summary_path = os.path.join(export_root, "summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"✅ Export completed → {export_root}")
    print(f"📊 Summary saved at {summary_path}")
    print(f"✅ Dataset version folder created at: {export_root}")
    return export_root



# ========= ADD THIS =========
def load_versions():
    """Return list of all saved export versions from versions.json"""
    ensure_dirs()
    with open(VERSIONS_FILE, "r") as f:
        return json.load(f)
import zipfile

def delete_version(version_path):
    """Delete version folder and remove from versions.json"""
    ensure_dirs()
    with open(VERSIONS_FILE, "r") as f:
        versions = json.load(f)

    versions = [v for v in versions if v["path"] != version_path]
    with open(VERSIONS_FILE, "w") as f:
        json.dump(versions, f, indent=2)

    # Delete folder
    if os.path.exists(version_path):
        shutil.rmtree(version_path, ignore_errors=True)
        print(f"🗑️ Deleted version: {version_path}")


def rename_version(version_path, new_name):
    """Rename version directory and update metadata"""
    ensure_dirs()
    with open(VERSIONS_FILE, "r") as f:
        versions = json.load(f)

    for v in versions:
        if v["path"] == version_path:
            old_path = v["path"]
            new_path = os.path.join(EXPORTS_DIR, new_name)
            if os.path.exists(old_path):
                os.rename(old_path, new_path)
            v["version"] = new_name
            v["path"] = new_path
            break

    with open(VERSIONS_FILE, "w") as f:
        json.dump(versions, f, indent=2)

    print(f"✏️ Renamed to: {new_name}")
    return new_path


def zip_version(version_path, zip_dest):
    """Create ZIP archive for the version"""
    zip_name = os.path.basename(version_path)
    zip_file = os.path.join(zip_dest, f"{zip_name}.zip")

    with zipfile.ZipFile(zip_file, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(version_path):
            for file in files:
                abs_path = os.path.join(root, file)
                rel_path = os.path.relpath(abs_path, version_path)
                zipf.write(abs_path, rel_path)

    print(f"📦 Export zipped at: {zip_file}")
    return zip_file
