import os
import tensorflow as tf
import json
import random
import shutil

def export_tfrecord(annotations, output_dir, img_size, train_split=0.8):
    """
    Exports dataset to TensorFlow TFRecord format.
    Compatible with TF Object Detection API.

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
        train_split: 0.8 = 80% for training
    """

    os.makedirs(output_dir, exist_ok=True)
    W, H = img_size

    # Shuffle and split
    random.shuffle(annotations)
    split_idx = int(len(annotations) * train_split)
    train_set = annotations[:split_idx]
    valid_set = annotations[split_idx:]

    # Unique classes
    all_classes = sorted({obj["label"] for ann in annotations for obj in ann["objects"]})
    class_to_id = {cls: i + 1 for i, cls in enumerate(all_classes)}

    def create_tf_example(ann):
        img_path = ann["image"]
        with tf.io.gfile.GFile(img_path, 'rb') as fid:
            encoded_jpg = fid.read()

        filename = os.path.basename(img_path).encode('utf8')
        image_format = b'jpg' if img_path.lower().endswith('.jpg') else b'png'

        xmins, xmaxs, ymins, ymaxs = [], [], [], []
        classes_text, classes = [], []

        for obj in ann["objects"]:
            x, y, w, h = obj["x"], obj["y"], obj["width"], obj["height"]

            # Convert absolute to normalized
            xmins.append(x / W)
            xmaxs.append((x + w) / W)
            ymins.append(y / H)
            ymaxs.append((y + h) / H)

            cls = obj["label"]
            classes_text.append(cls.encode('utf8'))
            classes.append(class_to_id[cls])

        tf_example = tf.train.Example(features=tf.train.Features(feature={
            'image/height': tf.train.Feature(int64_list=tf.train.Int64List(value=[H])),
            'image/width': tf.train.Feature(int64_list=tf.train.Int64List(value=[W])),
            'image/filename': tf.train.Feature(bytes_list=tf.train.BytesList(value=[filename])),
            'image/source_id': tf.train.Feature(bytes_list=tf.train.BytesList(value=[filename])),
            'image/encoded': tf.train.Feature(bytes_list=tf.train.BytesList(value=[encoded_jpg])),
            'image/format': tf.train.Feature(bytes_list=tf.train.BytesList(value=[image_format])),
            'image/object/bbox/xmin': tf.train.Feature(float_list=tf.train.FloatList(value=xmins)),
            'image/object/bbox/xmax': tf.train.Feature(float_list=tf.train.FloatList(value=xmaxs)),
            'image/object/bbox/ymin': tf.train.Feature(float_list=tf.train.FloatList(value=ymins)),
            'image/object/bbox/ymax': tf.train.Feature(float_list=tf.train.FloatList(value=ymaxs)),
            'image/object/class/text': tf.train.Feature(bytes_list=tf.train.BytesList(value=classes_text)),
            'image/object/class/label': tf.train.Feature(int64_list=tf.train.Int64List(value=classes)),
        }))
        return tf_example

    def export_subset(subset, name):
        tfrecord_path = os.path.join(output_dir, f"{name}.tfrecord")
        writer = tf.io.TFRecordWriter(tfrecord_path)

        subset_dir = os.path.join(output_dir, name)
        os.makedirs(subset_dir, exist_ok=True)

        for ann in subset:
            if os.path.exists(ann["image"]):
                shutil.copy2(ann["image"], subset_dir)
                example = create_tf_example(ann)
                writer.write(example.SerializeToString())

        writer.close()
        print(f"✅ TFRecord for {name} saved at: {tfrecord_path}")
        return tfrecord_path

    # Export train/valid sets
    train_record = export_subset(train_set, "train")
    valid_record = export_subset(valid_set, "valid")

    # Write label map
    label_map = "\n".join([f"item {{\n  id: {i}\n  name: '{cls}'\n}}" for i, cls in class_to_id.items()])
    with open(os.path.join(output_dir, "label_map.pbtxt"), "w") as f:
        f.write(label_map)

    # Summary
    summary = {
        "format": "TFRecord",
        "train_record": train_record,
        "valid_record": valid_record,
        "total_images": len(annotations),
        "train_images": len(train_set),
        "valid_images": len(valid_set),
        "classes": all_classes
    }

    with open(os.path.join(output_dir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"📦 TFRecord export complete → {output_dir}")
