import os
import json
import shutil
import random


def export_coco(annotations, output_dir, img_size, train_split=0.8):
    """
    Export dataset in COCO format.
    
    Parameters:
        annotations: list of dicts like:
            [
                {
                    "image": "path/to/image.jpg",
                    "objects": [
                        {"label": "cat", "x": 34, "y": 50, "width": 200, "height": 180}
                    ]
                }
            ]
        output_dir: export directory
        img_size: (width, height)
        train_split: float (default 0.8)
    """

    os.makedirs(output_dir, exist_ok=True)
    W, H = img_size

    # Folder structure (train/valid)
    for split in ["train", "valid"]:
        os.makedirs(os.path.join(output_dir, split, "images"), exist_ok=True)
        os.makedirs(os.path.join(output_dir, split, "annotations"), exist_ok=True)

    # Shuffle and split data
    random.shuffle(annotations)
    split_idx = int(len(annotations) * train_split)
    train_set = annotations[:split_idx]
    valid_set = annotations[split_idx:]

    # Build COCO-style dataset
    all_classes = sorted({obj["label"] for ann in annotations for obj in ann["objects"]})
    categories = [{"id": i + 1, "name": cls} for i, cls in enumerate(all_classes)]
    class_to_id = {cls: i + 1 for i, cls in enumerate(all_classes)}

    def build_coco_json(subset, subset_name):
        images_json = []
        annotations_json = []
        ann_id = 1

        subset_dir = os.path.join(output_dir, subset_name, "images")

        for i, ann in enumerate(subset):
            img_path = ann["image"]
            img_name = os.path.basename(img_path)
            new_path = os.path.join(subset_dir, img_name)
            shutil.copy2(img_path, new_path)

            image_id = i + 1
            images_json.append({
                "id": image_id,
                "file_name": img_name,
                "width": W,
                "height": H
            })

            for obj in ann["objects"]:
                x, y, w, h = obj["x"], obj["y"], obj["width"], obj["height"]
                category_id = class_to_id.get(obj["label"], 1)
                annotations_json.append({
                    "id": ann_id,
                    "image_id": image_id,
                    "category_id": category_id,
                    "bbox": [x, y, w, h],
                    "area": w * h,
                    "iscrowd": 0
                })
                ann_id += 1

        data = {
            "info": {
                "description": f"COCO Export - {subset_name}",
                "version": "1.0",
                "year": 2025
            },
            "images": images_json,
            "annotations": annotations_json,
            "categories": categories
        }

        with open(os.path.join(output_dir, subset_name, "annotations", f"{subset_name}.json"), "w") as f:
            json.dump(data, f, indent=2)

        print(f"✅ COCO {subset_name} exported → {subset_dir}")

    # Export both splits
    build_coco_json(train_set, "train")
    build_coco_json(valid_set, "valid")

    # Summary file
    summary = {
        "format": "COCO JSON",
        "total_images": len(annotations),
        "train_images": len(train_set),
        "valid_images": len(valid_set),
        "classes": all_classes,
        "structure": {
            "train": len(train_set),
            "valid": len(valid_set)
        }
    }

    with open(os.path.join(output_dir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"📦 COCO export complete → {output_dir}")
