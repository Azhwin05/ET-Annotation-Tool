import os
import xml.etree.ElementTree as ET
from xml.dom import minidom
import shutil
import random

def export_voc(annotations, output_dir, img_size, train_split=0.8):
    """
    Export dataset in Pascal VOC format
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

    # Create folder structure
    for split in ["train", "valid"]:
        os.makedirs(os.path.join(output_dir, split, "images"), exist_ok=True)
        os.makedirs(os.path.join(output_dir, split, "annotations"), exist_ok=True)

    # Shuffle and split
    random.shuffle(annotations)
    split_idx = int(len(annotations) * train_split)
    train_set = annotations[:split_idx]
    valid_set = annotations[split_idx:]

    def create_voc_xml(annotation, img_width, img_height):
        img_path = annotation["image"]
        img_name = os.path.basename(img_path)

        # Root
        root = ET.Element("annotation")

        ET.SubElement(root, "folder").text = "images"
        ET.SubElement(root, "filename").text = img_name

        size = ET.SubElement(root, "size")
        ET.SubElement(size, "width").text = str(img_width)
        ET.SubElement(size, "height").text = str(img_height)
        ET.SubElement(size, "depth").text = "3"

        ET.SubElement(root, "segmented").text = "0"

        for obj in annotation["objects"]:
            name = obj["label"]
            xmin = int(obj["x"])
            ymin = int(obj["y"])
            xmax = int(obj["x"] + obj["width"])
            ymax = int(obj["y"] + obj["height"])

            object_tag = ET.SubElement(root, "object")
            ET.SubElement(object_tag, "name").text = name
            ET.SubElement(object_tag, "pose").text = "Unspecified"
            ET.SubElement(object_tag, "truncated").text = "0"
            ET.SubElement(object_tag, "difficult").text = "0"

            bndbox = ET.SubElement(object_tag, "bndbox")
            ET.SubElement(bndbox, "xmin").text = str(xmin)
            ET.SubElement(bndbox, "ymin").text = str(ymin)
            ET.SubElement(bndbox, "xmax").text = str(xmax)
            ET.SubElement(bndbox, "ymax").text = str(ymax)

        # Beautify XML
        xml_str = minidom.parseString(ET.tostring(root)).toprettyxml(indent="   ")
        return xml_str

    def process_subset(subset, subset_name):
        img_folder = os.path.join(output_dir, subset_name, "images")
        ann_folder = os.path.join(output_dir, subset_name, "annotations")

        for ann in subset:
            img_path = ann["image"]
            img_name = os.path.basename(img_path)
            xml_path = os.path.join(ann_folder, os.path.splitext(img_name)[0] + ".xml")

            # Copy image
            if os.path.exists(img_path):
                shutil.copy2(img_path, os.path.join(img_folder, img_name))

            # Create and save XML
            xml_content = create_voc_xml(ann, W, H)
            with open(xml_path, "w", encoding="utf-8") as f:
                f.write(xml_content)

    # Process both splits
    process_subset(train_set, "train")
    process_subset(valid_set, "valid")

    print(f"✅ Pascal VOC export complete → {output_dir}")
