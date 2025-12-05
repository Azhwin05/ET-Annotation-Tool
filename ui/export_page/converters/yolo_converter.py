# ui/export_page/converters/yolo_converter.py
import os
import json
import shutil
import random

def export_yolo(annotations, output_dir, img_size, train_split=0.8):
    """
    annotations: [
        {
            "image": "path/to/image.jpg",
            "objects": [
                {"label": "class_name", "x": xmin, "y": ymin, "width": w, "height": h}
            ]
        }
    ]
    img_size: (width, height)
    train_split: ratio for training (0.8 = 80%)
    """

    os.makedirs(output_dir, exist_ok=True)
    W, H = img_size

    # Create YOLO folder structure
    for split in ["train", "valid"]:
        os.makedirs(os.path.join(output_dir, split, "images"), exist_ok=True)
        os.makedirs(os.path.join(output_dir, split, "labels"), exist_ok=True)

    # Shuffle and split
    random.shuffle(annotations)
    split_idx = int(len(annotations) * train_split)
    train_set = annotations[:split_idx]
    valid_set = annotations[split_idx:]

    # Get unique class names
    all_classes = sorted({obj["label"] for ann in annotations for obj in ann["objects"]})
    class_to_id = {cls: i for i, cls in enumerate(all_classes)}

    # Save class list
    with open(os.path.join(output_dir, "classes.txt"), "w") as f:
        f.write("\n".join(all_classes))

    # Helper to export subset
    def process_subset(subset, subset_name):
        img_folder = os.path.join(output_dir, subset_name, "images")
        lbl_folder = os.path.join(output_dir, subset_name, "labels")

        for ann in subset:
            img_path = ann["image"]
            img_name = os.path.basename(img_path)
            base_name = os.path.splitext(img_name)[0]

            # Copy image to split/images
            if os.path.exists(img_path):
                shutil.copy2(img_path, os.path.join(img_folder, img_name))

            # Write YOLO label file
            label_path = os.path.join(lbl_folder, f"{base_name}.txt")
            with open(label_path, "w") as f:
                for obj in ann["objects"]:
                    cls_name = obj["label"]
                    cls_id = class_to_id.get(cls_name, 0)

                    # Convert from absolute → normalized YOLO format
                    x_center = (obj["x"] + obj["width"] / 2) / W
                    y_center = (obj["y"] + obj["height"] / 2) / H
                    width = obj["width"] / W
                    height = obj["height"] / H

                    f.write(f"{cls_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}\n")

    # Export both splits
    process_subset(train_set, "train")
    process_subset(valid_set, "valid")

    # Write summary.json
    summary = {
        "format": "YOLO",
        "total_images": len(annotations),
        "train_images": len(train_set),
        "valid_images": len(valid_set),
        "classes": all_classes,
        "structure": {
            "train/images": len(train_set),
            "train/labels": len(train_set),
            "valid/images": len(valid_set),
            "valid/labels": len(valid_set)
        }
    }

    with open(os.path.join(output_dir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"✅ YOLO export complete → {output_dir}")
