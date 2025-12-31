#!/usr/bin/env python3
"""
Show raw YOLO detections - no estimation, just what YOLO sees.

Displays all objects detected by YOLOv8 in the image.

Usage:
    python show_yolo_detections.py --image test_images/snowboarding_016.jpeg
"""

import argparse
import cv2
import numpy as np
import matplotlib.pyplot as plt
from gear_embedder import GearEmbedder


# Color palette for different classes
COLORS = [
    (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0),
    (255, 0, 255), (0, 255, 255), (128, 0, 0), (0, 128, 0),
    (0, 0, 128), (128, 128, 0), (128, 0, 128), (0, 128, 128),
]


def get_yolo_detections(embedder, image_path, conf_threshold=0.25):
    """
    Get all YOLO detections from an image.

    Args:
        embedder: GearEmbedder instance
        image_path: Path to image
        conf_threshold: Confidence threshold

    Returns:
        List of detections with class name, confidence, and bbox
    """
    results = embedder.yolo(image_path, verbose=False)
    detections = []

    for result in results:
        boxes = result.boxes
        names = result.names  # Class names dict

        for box in boxes:
            cls_id = int(box.cls)
            conf = float(box.conf)

            if conf < conf_threshold:
                continue

            xyxy = box.xyxy[0].cpu().numpy()

            detections.append({
                'class_id': cls_id,
                'class_name': names[cls_id],
                'confidence': conf,
                'bbox': xyxy.tolist()  # [x1, y1, x2, y2]
            })

    return detections


def visualize_detections(image_path, detections):
    """
    Visualize YOLO detections on image.

    Args:
        image_path: Path to image
        detections: List of detection dicts

    Returns:
        Annotated image (RGB)
    """
    # Read image
    image = cv2.imread(image_path)
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Draw each detection
    for idx, det in enumerate(detections):
        x1, y1, x2, y2 = map(int, det['bbox'])
        class_name = det['class_name']
        confidence = det['confidence']
        class_id = det['class_id']

        # Get color for this class
        color = COLORS[class_id % len(COLORS)]

        # Draw bounding box
        cv2.rectangle(image_rgb, (x1, y1), (x2, y2), color, 3)

        # Create label
        label = f"{class_name} {confidence:.2f}"

        # Get label size for background
        (label_w, label_h), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2
        )

        # Draw label background
        cv2.rectangle(
            image_rgb,
            (x1, y1 - label_h - baseline - 5),
            (x1 + label_w, y1),
            color,
            -1
        )

        # Draw label text
        cv2.putText(
            image_rgb,
            label,
            (x1, y1 - baseline - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

    return image_rgb


def print_detections(detections):
    """Print text summary of detections."""
    print("\n" + "="*60)
    print("YOLO DETECTIONS")
    print("="*60 + "\n")

    if not detections:
        print("No objects detected")
        print("\nTry lowering the confidence threshold:")
        print("  --conf-threshold 0.1")
        return

    # Group by class
    by_class = {}
    for det in detections:
        class_name = det['class_name']
        if class_name not in by_class:
            by_class[class_name] = []
        by_class[class_name].append(det)

    print(f"Total objects detected: {len(detections)}\n")

    for class_name, dets in sorted(by_class.items()):
        print(f"{class_name.upper()}: {len(dets)} instance(s)")
        for i, det in enumerate(dets, 1):
            bbox = det['bbox']
            conf = det['confidence']
            print(f"  #{i}: confidence={conf:.3f}, bbox={[int(x) for x in bbox]}")
        print()


def main():
    parser = argparse.ArgumentParser(
        description='Show raw YOLO detections'
    )
    parser.add_argument(
        '--image',
        type=str,
        required=True,
        help='Path to image'
    )
    parser.add_argument(
        '--conf-threshold',
        type=float,
        default=0.25,
        help='Confidence threshold (default: 0.25)'
    )
    parser.add_argument(
        '--save',
        type=str,
        help='Optional path to save annotated image'
    )
    parser.add_argument(
        '--list-all',
        action='store_true',
        help='Show all 80 COCO classes that YOLO can detect'
    )

    args = parser.parse_args()

    print("="*60)
    print("YOLO OBJECT DETECTION")
    print("="*60)
    print()

    # Initialize
    print("Initializing YOLOv8...")
    embedder = GearEmbedder(yolo_model='yolov8n.pt')
    print()

    # List all classes if requested
    if args.list_all:
        print("YOLO can detect these 80 classes (COCO dataset):")
        print("-" * 60)
        results = embedder.yolo(args.image, verbose=False)
        names = results[0].names
        for idx, name in sorted(names.items()):
            print(f"  {idx:2d}: {name}")
        print("\n")

    # Detect
    print(f"Analyzing: {args.image}")
    print(f"Confidence threshold: {args.conf_threshold}")
    print()

    detections = get_yolo_detections(
        embedder,
        args.image,
        conf_threshold=args.conf_threshold
    )

    # Print summary
    print_detections(detections)

    if detections:
        # Visualize
        print("Creating visualization...")
        annotated = visualize_detections(args.image, detections)

        # Display
        plt.figure(figsize=(14, 10))
        plt.imshow(annotated)
        plt.title(f"YOLO Detections (threshold={args.conf_threshold})",
                 fontsize=14, fontweight='bold')
        plt.axis('off')
        plt.tight_layout()

        # Save if requested
        if args.save:
            plt.savefig(args.save, dpi=150, bbox_inches='tight')
            print(f"\n✓ Saved to: {args.save}")

        plt.show()

    print("\n" + "="*60)
    print("TIP: Common classes for snowboarding/skiing:")
    print("  - person (0)")
    print("  - skis (35)")
    print("  - snowboard (36)")
    print("  - sports ball (37)")
    print("  - backpack (24)")
    print("  - handbag (26)")
    print("="*60)


if __name__ == '__main__':
    main()
